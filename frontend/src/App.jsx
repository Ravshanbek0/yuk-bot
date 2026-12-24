import { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import { authTelegram } from "./api/client";
import LoginPage from "./pages/LoginPage";
import SearchPage from "./pages/SearchPage";
import CargoDetailPage from "./pages/CargoDetailPage";

export default function App() {
  const [ready, setReady] = useState(false);
  const [authed, setAuthed] = useState(false);

  useEffect(() => {
    const tg = window.Telegram?.WebApp;
    if (tg) {
      tg.ready();
      tg.expand();
    }

    const existing = sessionStorage.getItem("access_token");
    if (existing) {
      setAuthed(true);
      setReady(true);
      return;
    }

    const initData = tg?.initData;
    if (initData) {
      authTelegram(initData)
        .then((res) => {
          sessionStorage.setItem("access_token", res.data.access);
          setAuthed(true);
        })
        .catch(() => {})
        .finally(() => setReady(true));
    } else {
      setReady(true);
    }
  }, []);

  if (!ready) {
    return (
      <div style={{ display: "flex", justifyContent: "center", alignItems: "center", height: "100vh" }}>
        <span className="spinner" />
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={authed ? <Navigate to="/" /> : <LoginPage onAuth={() => setAuthed(true)} />} />
      <Route path="/" element={authed ? <SearchPage /> : <Navigate to="/login" />} />
      <Route path="/cargo/:id" element={authed ? <CargoDetailPage /> : <Navigate to="/login" />} />
    </Routes>
  );
}
