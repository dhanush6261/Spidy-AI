// Spidy AI — Root Application with React Router
import { lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '@/contexts/AuthContext';
import { ThemeProvider } from '@/contexts/ThemeContext';
import { ToastProvider } from '@/contexts/ToastContext';
import MainLayout from '@/layouts/MainLayout';
import AuthLayout from '@/layouts/AuthLayout';

const Login = lazy(() => import('@/pages/Auth/Login'));
const Register = lazy(() => import('@/pages/Auth/Register'));
const ForgotPassword = lazy(() => import('@/pages/Auth/ForgotPassword'));
const ResetPassword = lazy(() => import('@/pages/Auth/ResetPassword'));
const Dashboard = lazy(() => import('@/pages/Dashboard'));
const ChatPage = lazy(() => import('@/pages/Chat'));
const MemoryPage = lazy(() => import('@/pages/Memory'));
const ProfilesPage = lazy(() => import('@/pages/Profiles'));
const TasksPage = lazy(() => import('@/pages/Tasks'));
const DocumentsPage = lazy(() => import('@/pages/Documents'));
const AutomationPage = lazy(() => import('@/pages/Automation'));
const SettingsPage = lazy(() => import('@/pages/Settings'));
const LogsPage = lazy(() => import('@/pages/Logs'));
const NotFound = lazy(() => import('@/pages/NotFound'));

function RouteLoader() {
  return (
    <div style={{ padding: 32, color: 'var(--text-muted)', fontSize: '0.9rem' }}>
      Loading…
    </div>
  );
}

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5,  // 5 minutes
      retry: 1,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <AuthProvider>
          <ToastProvider>
            <BrowserRouter>
              <Suspense fallback={<RouteLoader />}>
                <Routes>
                {/* Auth Routes */}
                <Route element={<AuthLayout />}>
                  <Route path="/login"           element={<Login />} />
                  <Route path="/register"        element={<Register />} />
                  <Route path="/forgot-password" element={<ForgotPassword />} />
                  <Route path="/reset-password"  element={<ResetPassword />} />
                </Route>

                {/* Protected App Routes */}
                <Route element={<MainLayout />}>
                  <Route index element={<Navigate to="/dashboard" replace />} />
                  <Route path="/dashboard"  element={<Dashboard />} />
                  <Route path="/chat"       element={<ChatPage />} />
                  <Route path="/chat/:chatId" element={<ChatPage />} />
                  <Route path="/memory"     element={<MemoryPage />} />
                  <Route path="/profiles"   element={<ProfilesPage />} />
                  <Route path="/tasks"      element={<TasksPage />} />
                  <Route path="/documents"  element={<DocumentsPage />} />
                  <Route path="/automation" element={<AutomationPage />} />
                  <Route path="/settings"   element={<SettingsPage />} />
                  <Route path="/logs"       element={<LogsPage />} />
                </Route>

                {/* 404 */}
                <Route path="*" element={<NotFound />} />
                </Routes>
              </Suspense>
            </BrowserRouter>
          </ToastProvider>
        </AuthProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
