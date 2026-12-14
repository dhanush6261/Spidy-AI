// Spidy AI — Root Application with React Router
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '@/contexts/AuthContext';
import { ThemeProvider } from '@/contexts/ThemeContext';
import { ToastProvider } from '@/contexts/ToastContext';
import MainLayout from '@/layouts/MainLayout';
import AuthLayout from '@/layouts/AuthLayout';
import Login from '@/pages/Auth/Login';
import Register from '@/pages/Auth/Register';
import Dashboard from '@/pages/Dashboard';
import ChatPage from '@/pages/Chat';
import MemoryPage from '@/pages/Memory';
import ProfilesPage from '@/pages/Profiles';
import TasksPage from '@/pages/Tasks';
import DocumentsPage from '@/pages/Documents';
import AutomationPage from '@/pages/Automation';
import SettingsPage from '@/pages/Settings';
import LogsPage from '@/pages/Logs';
import NotFound from '@/pages/NotFound';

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
              <Routes>
                {/* Auth Routes */}
                <Route element={<AuthLayout />}>
                  <Route path="/login"    element={<Login />} />
                  <Route path="/register" element={<Register />} />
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
            </BrowserRouter>
          </ToastProvider>
        </AuthProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
