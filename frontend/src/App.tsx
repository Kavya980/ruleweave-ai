
import { BrowserRouter, Navigate, Route, Routes, Outlet } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AppShell } from './components/AppShell';
import { LandingPage } from './pages/LandingPage';
import { AuthPage } from './pages/AuthPage';
import { DashboardPage } from './pages/DashboardPage';
import { WorkspacePage } from './pages/WorkspacePage';
import { ChangeIntelligencePage } from './pages/ChangeIntelligencePage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false }
  }
});

function ProtectedRoute() {
  const token = localStorage.getItem('rw_access_token');
  return token ? <Outlet /> : <Navigate to="/login" replace />;
}

function GuestRoute({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('rw_access_token');
  return token ? <Navigate to="/app" replace /> : <>{children}</>;
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />

          <Route path="/login" element={
            <GuestRoute><AuthPage mode="login" /></GuestRoute>
          } />

          <Route path="/register" element={
            <GuestRoute><AuthPage mode="register" /></GuestRoute>
          } />

          <Route path="/forgot-password" element={<AuthPage mode="forgot" />} />

          <Route element={<ProtectedRoute />}>
            <Route path="/app" element={<AppShell />}>
              <Route index element={<DashboardPage />} />
              <Route path="changes" element={<ChangeIntelligencePage />} />
              {[
                'feed', 'explorer', 'impact', 'agents', 'knowledge',
                'sources', 'archives', 'notifications', 'saved',
                'interests', 'reports', 'profile', 'settings',
                'admin', 'monitoring', 'versions', 'verification'
              ].map(path => (
                <Route key={path} path={path} element={<WorkspacePage />} />
              ))}
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
