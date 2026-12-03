export interface FarmerProfile {
  id: number;
  state: string;
  district: string;
  village: string;
  farm_location: string;
  latitude: number | null;
  longitude: number | null;
  farm_size_acres: number;
  primary_crops: string | null;
  verification_status: string;
}

export interface BuyerProfile {
  id: number;
  business_name: string;
  business_location: string;
  state: string;
  district: string | null;
  latitude: number | null;
  longitude: number | null;
  buyer_type: string;
  gst_or_license_no: string | null;
  verification_status: string;
}

export interface User {
  id: number;
  email: string;
  mobile_number: string;
  full_name: string;
  role: "farmer" | "buyer" | "admin";
  is_active: boolean;
  is_verified: boolean;
  preferred_language: "en" | "kn";
  created_at: string;
  farmer_profile?: FarmerProfile | null;
  buyer_profile?: BuyerProfile | null;
}

export interface CropCategory {
  id: number;
  name: string;
  name_kn?: string | null;
  slug: string;
  description?: string | null;
  display_order: number;
  crop_count: number;
}

export interface CropImage {
  id: number;
  crop_id: number;
  image_url: string;
  alt_text?: string | null;
  source_attribution?: string | null;
  license_info?: string | null;
  is_primary: boolean;
}

export interface LatestPriceSummary {
  market_name: string;
  district: string;
  state: string;
  arrival_date: string;
  min_price: number;
  max_price: number;
  modal_price: number;
  price_unit: string;
  source_name: string;
  commodity_name?: string | null;
  freshness_status?: string;
  freshness_label?: string;
  price_age_days?: number;
}

export interface Crop {
  id: number;
  category_id: number;
  category_name?: string | null;
  name: string;
  name_kn?: string | null;
  slug: string;
  agmarknet_commodity_name?: string | null;
  variety?: string | null;
  description: string;
  standard_unit: string;
  season?: string | null;
  harvest_months?: string | null;
  is_active: boolean;
  primary_image_url?: string | null;
  images: CropImage[];
  latest_market_price?: LatestPriceSummary | null;
  created_at: string;
}

export interface TraceabilityRecord {
  trace_code: string;
  qr_image_url?: string | null;
  farmer_name: string;
  crop_name: string;
  variety?: string | null;
  harvest_date: string;
  quantity_quintals: number;
  quality_grade: string;
  origin_location: string;
}

export interface CropListing {
  id: number;
  farmer_id: number;
  farmer_name?: string | null;
  farmer_district?: string | null;
  farmer_verified: boolean;
  crop_id: number;
  crop_name?: string | null;
  category_name?: string | null;
  variety?: string | null;
  quantity_quintals: number;
  available_quantity_quintals: number;
  expected_price_per_quintal: number;
  quality_grade: string;
  harvest_date: string;
  state: string;
  district: string;
  location_text: string;
  latitude?: number | null;
  longitude?: number | null;
  description?: string | null;
  status: string;
  primary_image_url?: string | null;
  images: { id: number; image_url: string; is_primary: boolean }[];
  traceability?: TraceabilityRecord | null;
  latest_mandi_modal_price?: number | null;
  latest_mandi_modal_date?: string | null;
  latest_mandi_source?: string | null;
  is_sample?: boolean;
  created_at: string;
}

export interface Negotiation {
  id: number;
  enquiry_id: number;
  sender_id: number;
  sender_name?: string | null;
  sender_role: string;
  offer_price_per_quintal: number;
  quantity_quintals: number;
  action_type: string;
  message?: string | null;
  created_at: string;
}

export interface Enquiry {
  id: number;
  listing_id: number;
  crop_name?: string | null;
  buyer_id: number;
  buyer_name?: string | null;
  buyer_business_name?: string | null;
  farmer_id: number;
  farmer_name?: string | null;
  requested_quantity_quintals: number;
  proposed_price_per_quintal: number;
  message: string;
  status: string;
  negotiations: Negotiation[];
  created_at: string;
  updated_at: string;
}

export interface OrderItem {
  id: number;
  listing_id?: number | null;
  crop_id: number;
  crop_name?: string | null;
  quantity_quintals: number;
  agreed_price_per_quintal: number;
  subtotal_inr: number;
}

export interface Order {
  id: number;
  order_number: string;
  enquiry_id?: number | null;
  buyer_id: number;
  buyer_name?: string | null;
  farmer_id: number;
  farmer_name?: string | null;
  total_amount_inr: number;
  delivery_location: string;
  transport_notes?: string | null;
  status: string;
  buyer_confirmed_at?: string | null;
  farmer_confirmed_at?: string | null;
  completed_at?: string | null;
  items: OrderItem[];
  created_at: string;
}

export interface Market {
  id: number;
  name: string;
  state: string;
  district: string;
  taluk_or_city?: string | null;
  market_type: string;
  latitude?: number | null;
  longitude?: number | null;
  enam_enabled: boolean;
}

export interface MarketPrice {
  id: number;
  crop_id?: number | null;
  market_id: number;
  commodity_name: string;
  variety?: string | null;
  grade?: string | null;
  state: string;
  district: string;
  market_name: string;
  arrival_date: string;
  min_price: number;
  max_price: number;
  modal_price: number;
  price_unit: string;
  arrival_quantity_tonnes?: number | null;
  price_type: string;
  source_name: string;
  source_record_id?: string | null;
  is_official: boolean;
  freshness_status?: string;
  freshness_label?: string;
  price_age_days?: number;
  created_at: string;
}

export interface PredictionResponse {
  status: string;
  commodity_name: string;
  market_name: string;
  last_actual_date?: string | null;
  last_actual_price?: number | null;
  price_unit: string;
  model_used?: string | null;
  model_version?: string | null;
  evaluation_metrics?: {
    mae: number;
    rmse: number;
    mape: number;
    smape: number;
    training_rows: number;
    validation_rows: number;
    validation_method: string;
    model_comparison?: Record<string, Record<string, number>> | null;
  } | null;
  prediction_generated_at?: string | null;
  forecasts: {
    target_date: string;
    horizon_days: number;
    predicted_price: number;
    lower_bound?: number | null;
    upper_bound?: number | null;
  }[];
  uncertainty_note: string;
  weather_context?: Record<string, any> | null;
  insufficient_data_reason?: string | null;
}

export interface PriceAlert {
  id: number;
  user_id: number;
  crop_id: number;
  crop_name?: string | null;
  market_id?: number | null;
  market_name?: string | null;
  target_price_per_quintal: number;
  condition: "above" | "below";
  alert_basis: "actual_mandi_price" | "forecast_price";
  is_active: boolean;
  last_triggered_at?: string | null;
  created_at: string;
}

export interface GroupSellingPool {
  id: number;
  creator_farmer_id: number;
  creator_name?: string | null;
  crop_id: number;
  crop_name?: string | null;
  title: string;
  district: string;
  target_quantity_quintals: number;
  current_quantity_quintals: number;
  asking_price_per_quintal: number;
  harvest_window_end?: string | null;
  description?: string | null;
  status: string;
  members: {
    id: number;
    farmer_id: number;
    farmer_name?: string | null;
    contributed_quantity_quintals: number;
    notes?: string | null;
    joined_at: string;
  }[];
  created_at: string;
}

export interface UnmappedMarketPrice {
  market_id: number;
  market_name: string;
  district: string;
  state: string;
  latest_modal_price: number;
  latest_price_date: string;
  price_age_days: number;
  is_historical: boolean;
  source_name: string;
  note: string;
}

export interface DynamicCommodity {
  commodity_name: string;
  crop_id?: number | null;
  crop_name?: string | null;
  category_name?: string | null;
  record_count: number;
  earliest_arrival_date?: string | null;
  latest_arrival_date?: string | null;
}

export interface Warehouse {
  id: number;
  name: string;
  operator_name: string;
  ownership_type: "government" | "cooperative" | "private";
  storage_type: "cwc" | "kswc" | "fci" | "govt_grain" | "cooperative" | "private" | "cold_storage";
  address: string;
  district: string;
  taluk?: string | null;
  state: string;
  latitude?: number | null;
  longitude?: number | null;
  contact_phone?: string | null;
  contact_email?: string | null;
  capacity_mt?: number | null;
  supported_commodities?: string | null;
  operating_hours?: string | null;
  wdra_reg_no?: string | null;
  source_of_information: string;
  last_verification_date?: string | null;
  public_booking_confirmed: boolean;
  verification_status: string;
  is_active: boolean;
  distance_km?: number | null;
  created_at: string;
}

export interface WarehouseEnquiry {
  id: number;
  warehouse_id: number;
  warehouse_name?: string | null;
  warehouse_district?: string | null;
  user_id: number;
  requester_name?: string | null;
  commodity_name: string;
  quantity_mt: number;
  expected_storage_days: number;
  preferred_start_date: string;
  purpose: "enquiry" | "booking_request";
  message: string;
  status: string;
  operator_notes?: string | null;
  created_at: string;
}
