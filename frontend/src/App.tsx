import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Navbar } from "./components/Navbar";
import { SafetyBanner } from "./components/SafetyBanner";
import { AuthProvider } from "./context/AuthContext";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { CustomerReservationsPage } from "./pages/CustomerReservationsPage";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { MedicineDetailPage } from "./pages/MedicineDetailPage";
import { PharmacyDashboardPage } from "./pages/PharmacyDashboardPage";
import { PharmacyInventoryPage } from "./pages/PharmacyInventoryPage";
import { PharmacyReservationsPage } from "./pages/PharmacyReservationsPage";
import { RegisterPage } from "./pages/RegisterPage";
import { SearchPage } from "./pages/SearchPage";
import { ShortagesPage } from "./pages/ShortagesPage";

const queryClient = new QueryClient();

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <div className="min-h-screen bg-slate-50">
            <SafetyBanner />
            <Navbar />
            <main id="main-content" className="pb-12">
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/search" element={<SearchPage />} />
                <Route path="/shortages" element={<ShortagesPage />} />
                <Route path="/medicines/:medicineId" element={<MedicineDetailPage />} />
                <Route path="/reservations" element={<CustomerReservationsPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/pharmacy/dashboard" element={<PharmacyDashboardPage />} />
                <Route path="/pharmacy/inventory" element={<PharmacyInventoryPage />} />
                <Route path="/pharmacy/reservations" element={<PharmacyReservationsPage />} />
                <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </main>
          </div>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
