// frontend/src/Router.tsx
import { createBrowserRouter, RouterProvider } from 'react-router-dom';
import AppLayout from './components/layout/AppLayout';
import ProtectedRoute from './components/ProtectedRoute';
import Dashboard from './pages/Dashboard';
import Transactions from './pages/Transactions';
import HistoricImport from './pages/HistoricImport';
import Settings from './pages/Settings';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import PageTransition from './components/PageTransition';

const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <ProtectedRoute>
        <AppLayout />
      </ProtectedRoute>
    ),
    children: [
      {
        path: '/',
        element: <PageTransition><Dashboard /></PageTransition>,
      },
      {
        path: '/transactions',
        element: <PageTransition><Transactions /></PageTransition>,
      },
      {
        path: '/historic-import',
        element: <PageTransition><HistoricImport /></PageTransition>,
      },
      {
        path: '/settings',
        element: <PageTransition><Settings /></PageTransition>,
      },
    ],
  },
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/register',
    element: <RegisterPage />,
  },
]);

function Router() {
  return <RouterProvider router={router} />;
}

export default Router;
