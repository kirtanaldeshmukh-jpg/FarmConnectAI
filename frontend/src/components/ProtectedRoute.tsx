import React from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

interface ProtectedRouteProps {
  allowedRoles: Array<"farmer" | "buyer" | "admin">;
  children: React.ReactNode;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ allowedRoles, children }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <div className="rounded-xl border border-agri-100 bg-white px-6 py-4 text-sm font-medium text-agri-700 shadow-sm">
          Verifying session...
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (!allowedRoles.includes(user.role)) {
    const fallback =
      user.role === "farmer"
        ? "/dashboard/farmer"
        : user.role === "buyer"
        ? "/dashboard/buyer"
        : "/dashboard/admin";
    return <Navigate to={fallback} replace />;
  }

  return <>{children}</>;
};
