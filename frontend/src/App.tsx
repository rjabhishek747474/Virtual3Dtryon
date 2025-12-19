import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from '@/lib/auth-context'
import { Toaster } from '@/components/ui/toaster'

// Pages
import LoginPage from '@/pages/auth/LoginPage'
import RegisterPage from '@/pages/auth/RegisterPage'
import DashboardLayout from '@/layouts/DashboardLayout'
import OverviewPage from '@/pages/dashboard/OverviewPage'
import ProductsPage from '@/pages/dashboard/ProductsPage'
import TryOnsPage from '@/pages/dashboard/TryOnsPage'
import SettingsPage from '@/pages/dashboard/SettingsPage'
import WidgetDemo from '@/pages/WidgetDemo'

function App() {
    return (
        <AuthProvider>
            <Routes>
                {/* Public routes */}
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route path="/widget-demo" element={<WidgetDemo />} />

                {/* Dashboard routes (protected) */}
                <Route path="/dashboard" element={<DashboardLayout />}>
                    <Route index element={<OverviewPage />} />
                    <Route path="products" element={<ProductsPage />} />
                    <Route path="tryons" element={<TryOnsPage />} />
                    <Route path="settings" element={<SettingsPage />} />
                </Route>

                {/* Redirect root to dashboard */}
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
            </Routes>
            <Toaster />
        </AuthProvider>
    )
}

export default App
