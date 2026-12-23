import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import { AuthProvider } from '@/context/AuthContext';
import { ToastProvider } from '@/context/ToastContext';
import { AppShell } from '@/components/layout/AppShell';
import { ProtectedRoute } from '@/components/layout/ProtectedRoute';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage } from '@/pages/LoginPage';
import { RegisterPage } from '@/pages/RegisterPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { TextAnalysisPage } from '@/pages/TextAnalysisPage';
import { MediaAnalysisPage } from '@/pages/MediaAnalysisPage';
import { ResultsPage } from '@/pages/ResultsPage';
import { HistoryPage } from '@/pages/HistoryPage';
import { AnalyticsPage } from '@/pages/AnalyticsPage';
import { ProfilePage } from '@/pages/ProfilePage';
import { AdminPage } from '@/pages/AdminPage';

const Wrapped: React.FC<{ children: React.ReactNode; admin?: boolean }> = ({
  children,
  admin = false,
}) => (
  <ProtectedRoute requireAdmin={admin}>
    <AppShell>{children}</AppShell>
  </ProtectedRoute>
);

export const App: React.FC = () => {
  return (
    <MotionConfig reducedMotion="user">
      <AuthProvider>
        <ToastProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              <Route path="/dashboard" element={<Wrapped><DashboardPage /></Wrapped>} />
              <Route path="/analyze/text" element={<Wrapped><TextAnalysisPage /></Wrapped>} />
              <Route path="/analyze/image" element={<Wrapped><MediaAnalysisPage modality="image" /></Wrapped>} />
              <Route path="/analyze/video" element={<Wrapped><MediaAnalysisPage modality="video" /></Wrapped>} />
              <Route path="/analyze/audio" element={<Wrapped><MediaAnalysisPage modality="audio" /></Wrapped>} />
              <Route path="/results/:id" element={<Wrapped><ResultsPage /></Wrapped>} />
              <Route path="/history" element={<Wrapped><HistoryPage /></Wrapped>} />
              <Route path="/analytics" element={<Wrapped><AnalyticsPage /></Wrapped>} />
              <Route path="/profile" element={<Wrapped><ProfilePage /></Wrapped>} />
              <Route path="/admin" element={<Wrapped admin><AdminPage /></Wrapped>} />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </MotionConfig>
  );
};

export default App;
