import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import App from './App';
import reportWebVitals from './reportWebVitals';
import { Auth0Provider } from "@auth0/auth0-react";

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <Auth0Provider
      domain="dev-1746pzzjyu67rigy.eu.auth0.com"
      clientId="x88q5FcRkPGNGm0ns0tEO5P4Udde6JKm"
      authorizationParams={{ 
        redirect_uri: window.location.origin,
        audience: "https://api.dashcam",
        scope: "openid profile email",
    }}
    >
      <App />
    </Auth0Provider>
  </React.StrictMode>
);

// If you want to start measuring performance in your app, pass a function
// to log results (for example: reportWebVitals(console.log))
// or send to an analytics endpoint. Learn more: https://bit.ly/CRA-vitals
reportWebVitals();
