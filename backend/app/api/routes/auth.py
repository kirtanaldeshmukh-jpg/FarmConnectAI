from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
import jwt
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload
from app.core.deps import get_current_user, require_buyer, require_farmer
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.models.user import BuyerProfile, FarmerProfile, User
from app.schemas.auth import (
    BuyerProfileUpdate,
    BuyerRegisterRequest,
    FarmerProfileUpdate,
    FarmerRegisterRequest,
    LoginRequest,
    RefreshRequest,
    TokenResponse,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _issue_tokens(user: User) -> TokenResponse:
    access = create_access_token(subject=user.id, role=user.role)
    refresh = create_refresh_token(subject=user.id, role=user.role)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserOut.model_validate(user),
    )


def _check_duplicate_user(db: Session, email: str, mobile: str) -> None:
    existing = (
        db.query(User)
        .filter(or_(User.email == email.lower(), User.mobile_number == mobile.strip()))
        .first()
    )
    if existing:
        if existing.email == email.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this mobile number already exists",
        )


@router.post("/register/farmer", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_farmer(payload: FarmerRegisterRequest, db: Session = Depends(get_db)):
    _check_duplicate_user(db, payload.email, payload.mobile_number)

    user = User(
        email=payload.email.lower(),
        mobile_number=payload.mobile_number.strip(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="farmer",
        preferred_language=payload.preferred_language,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    profile = FarmerProfile(
        user_id=user.id,
        state=payload.state.strip(),
        district=payload.district.strip(),
        village=payload.village.strip(),
        farm_location=payload.farm_location.strip(),
        farm_size_acres=payload.farm_size_acres,
        primary_crops=payload.primary_crops,
        latitude=payload.latitude,
        longitude=payload.longitude,
        verification_status="pending",
    )
    db.add(profile)
    db.commit()

    user = (
        db.query(User)
        .options(joinedload(User.farmer_profile), joinedload(User.buyer_profile))
        .filter(User.id == user.id)
        .first()
    )
    return _issue_tokens(user)


@router.post("/register/buyer", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_buyer(payload: BuyerRegisterRequest, db: Session = Depends(get_db)):
    _check_duplicate_user(db, payload.email, payload.mobile_number)

    user = User(
        email=payload.email.lower(),
        mobile_number=payload.mobile_number.strip(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="buyer",
        preferred_language=payload.preferred_language,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    profile = BuyerProfile(
        user_id=user.id,
        business_name=payload.business_name.strip(),
        business_location=payload.business_location.strip(),
        state=payload.state.strip(),
        district=payload.district.strip() if payload.district else None,
        buyer_type=payload.buyer_type,
        gst_or_license_no=payload.gst_or_license_no,
        latitude=payload.latitude,
        longitude=payload.longitude,
        verification_status="pending",
    )
    db.add(profile)
    db.commit()

    user = (
        db.query(User)
        .options(joinedload(User.farmer_profile), joinedload(User.buyer_profile))
        .filter(User.id == user.id)
        .first()
    )
    return _issue_tokens(user)


def _authenticate_user(db: Session, identifier: str, password: str) -> User:
    clean_id = identifier.strip()
    user = (
        db.query(User)
        .options(joinedload(User.farmer_profile), joinedload(User.buyer_profile))
        .filter(or_(User.email == clean_id.lower(), User.mobile_number == clean_id))
        .first()
    )
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/mobile number or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact admin.",
        )
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = _authenticate_user(db, payload.identifier, payload.password)
    return _issue_tokens(user)


@router.post("/token", response_model=TokenResponse, include_in_schema=False)
def login_oauth2_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = _authenticate_user(db, form_data.username, form_data.password)
    return _issue_tokens(user)


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
        if decoded.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )
        user_id = int(decoded["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid or expired",
        )

    user = (
        db.query(User)
        .options(joinedload(User.farmer_profile), joinedload(User.buyer_profile))
        .filter(User.id == user_id, User.is_active.is_(True))
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return _issue_tokens(user)


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/me/farmer", response_model=UserOut)
def update_farmer_profile(
    payload: FarmerProfileUpdate,
    current_user: User = Depends(require_farmer),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language

    profile = current_user.farmer_profile
    if not profile:
        raise HTTPException(status_code=404, detail="Farmer profile not found")

    for field in (
        "state",
        "district",
        "village",
        "farm_location",
        "farm_size_acres",
        "primary_crops",
        "latitude",
        "longitude",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val.strip() if isinstance(val, str) else val)

    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)


@router.put("/me/buyer", response_model=UserOut)
def update_buyer_profile(
    payload: BuyerProfileUpdate,
    current_user: User = Depends(require_buyer),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language

    profile = current_user.buyer_profile
    if not profile:
        raise HTTPException(status_code=404, detail="Buyer profile not found")

    for field in (
        "business_name",
        "business_location",
        "state",
        "district",
        "buyer_type",
        "gst_or_license_no",
        "latitude",
        "longitude",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val.strip() if isinstance(val, str) else val)

    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)
