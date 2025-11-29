// frontend/src/main.ts
import React from 'react';
import ReactDOM from 'react-dom/client';
import AppWrapper from './App'; // Import the AppWrapper component
import './style.css'; // Import global styles

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <AppWrapper /> {/* Render the AppWrapper component */}
  </React.StrictMode>,
);
