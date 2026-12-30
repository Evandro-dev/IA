import '@/features/auth/proof';
import { createBrowserRouter, RouterProvider } from 'react-router';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app/App';
import { ScreenFailure } from './app/ScreenFailure';
import './styles.css';
const root = document.getElementById('root');
if (!root) throw new Error('Elemento raiz ausente');
const router = createBrowserRouter([
  { path: '*', element: <App />, errorElement: <ScreenFailure /> },
]);
createRoot(root).render(
  <StrictMode>
    <RouterProvider router={router} />
  </StrictMode>,
);
