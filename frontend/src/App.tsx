import React from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { Footer } from "./components/Footer";
import { Navbar } from "./components/Navbar";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { LanguageProvider } from "./context/LanguageContext";
import { AdminDashboard } from "./dashboards/AdminDashboard";
import { BuyerDashboard } from "./dashboards/BuyerDashboard";
import { FarmerDashboard } from "./dashboards/FarmerDashboard";
import { CataloguePage } from "./pages/CataloguePage";
import { CropDetailPage } from "./pages/CropDetailPage";
import { GroupSellingPage } from "./pages/GroupSellingPage";
import { HomePage } from "./pages/HomePage";
import { ListingDetailPage } from "./pages/ListingDetailPage";
import { LoginPage } from "./pages/LoginPage";
import { MarketAdvisorPage } from "./pages/MarketAdvisorPage";
import { MarketPricesPage } from "./pages/MarketPricesPage";
import { MarketplacePage } from "./pages/MarketplacePage";
import { PredictionsPage } from "./pages/PredictionsPage";
import { RegisterBuyerPage } from "./pages/RegisterBuyerPage";
import { RegisterFarmerPage } from "./pages/RegisterFarmerPage";
import { WarehousesPage } from "./pages/WarehousesPage";

export const App: React.FC = () => {
  return (
    <LanguageProvider>
      <AuthProvider>
        <BrowserRouter>
          <div className="flex min-h-screen flex-col bg-slate-50">
            <Navbar />
            <main className="flex-1">
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register/farmer" element={<RegisterFarmerPage />} />
                <Route path="/register/buyer" element={<RegisterBuyerPage />} />
                <Route path="/catalogue" element={<CataloguePage />} />
                <Route path="/catalogue/:id" element={<CropDetailPage />} />
                <Route path="/market-prices" element={<MarketPricesPage />} />
                <Route path="/predictions" element={<PredictionsPage />} />
                <Route path="/advisor" element={<MarketAdvisorPage />} />
                <Route path="/warehouses" element={<WarehousesPage />} />
                <Route path="/marketplace" element={<MarketplacePage />} />
                <Route path="/marketplace/:id" element={<ListingDetailPage />} />
                <Route path="/group-selling" element={<GroupSellingPage />} />

                <Route
                  path="/dashboard/farmer"
                  element={
                    <ProtectedRoute allowedRoles={["farmer"]}>
                      <FarmerDashboard />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/dashboard/buyer"
                  element={
                    <ProtectedRoute allowedRoles={["buyer"]}>
                      <BuyerDashboard />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/dashboard/admin"
                  element={
                    <ProtectedRoute allowedRoles={["admin"]}>
                      <AdminDashboard />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="*"
                  element={
                    <div className="mx-auto max-w-xl px-4 py-16 text-center">
                      <h1 className="text-2xl font-bold text-slate-900">Page Not Found</h1>
                      <p className="mt-2 text-sm text-slate-600">
                        The requested page does not exist on KrishiSetu Karnataka.
                      </p>
                      <Link
                        to="/"
                        className="mt-5 inline-flex rounded-xl bg-agri-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-agri-700"
                      >
                        Back to Home
                      </Link>
                    </div>
                  }
                />
              </Routes>
            </main>
            <Footer />
          </div>
        </BrowserRouter>
      </AuthProvider>
    </LanguageProvider>
  );
};

export default App;
