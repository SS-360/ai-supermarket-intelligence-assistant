import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ChatWidget from "./components/ChatWidget";
import Footer from "./components/Footer";
import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { CartProvider } from "./context/CartContext";
import AdminAiMlPage from "./pages/admin/AdminAiMlPage";
import AdminDashboardPage from "./pages/admin/AdminDashboardPage";
import AdminExpiryPage from "./pages/admin/AdminExpiryPage";
import AdminImportsPage from "./pages/admin/AdminImportsPage";
import AdminInventoryPage from "./pages/admin/AdminInventoryPage";
import AdminLayout from "./pages/admin/AdminLayout";
import AdminOffersPage from "./pages/admin/AdminOffersPage";
import AdminProductsPage from "./pages/admin/AdminProductsPage";
import AdminSalesPage from "./pages/admin/AdminSalesPage";
import AdminUsersPage from "./pages/admin/AdminUsersPage";
import AssistantPage from "./pages/customer/AssistantPage";
import CartPage from "./pages/customer/CartPage";
import CatalogPage from "./pages/customer/CatalogPage";
import HomePage from "./pages/customer/HomePage";
import LoginPage from "./pages/customer/LoginPage";
import ProductDetailPage from "./pages/customer/ProductDetailPage";
import ProfilePage from "./pages/customer/ProfilePage";
import RegisterPage from "./pages/customer/RegisterPage";

function CustomerShell({ children }) {
  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <Navbar />
      <main style={{ flex: 1 }}>{children}</main>
      <Footer />
      <ChatWidget />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <CartProvider>
          <Routes>
            <Route path="/" element={<CustomerShell><HomePage /></CustomerShell>} />
            <Route path="/catalog" element={<CustomerShell><CatalogPage /></CustomerShell>} />
            <Route path="/products/:id" element={<CustomerShell><ProductDetailPage /></CustomerShell>} />
            <Route path="/assistant" element={<CustomerShell><AssistantPage /></CustomerShell>} />
            <Route path="/cart" element={<CustomerShell><CartPage /></CustomerShell>} />
            <Route path="/login" element={<CustomerShell><LoginPage /></CustomerShell>} />
            <Route path="/register" element={<CustomerShell><RegisterPage /></CustomerShell>} />
            <Route
              path="/profile"
              element={
                <CustomerShell>
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                </CustomerShell>
              }
            />

            <Route
              path="/admin"
              element={
                <ProtectedRoute adminOnly>
                  <AdminLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<AdminDashboardPage />} />
              <Route path="products" element={<AdminProductsPage />} />
              <Route path="inventory" element={<AdminInventoryPage />} />
              <Route path="expiry" element={<AdminExpiryPage />} />
              <Route path="offers" element={<AdminOffersPage />} />
              <Route path="sales" element={<AdminSalesPage />} />
              <Route path="ai-ml" element={<AdminAiMlPage />} />
              <Route path="imports" element={<AdminImportsPage />} />
              <Route path="users" element={<AdminUsersPage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </CartProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
