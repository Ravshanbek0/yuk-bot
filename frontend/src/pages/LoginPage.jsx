import { useEffect, useRef } from "react";
import { authTelegram, devLogin } from "../api/client";
import styles from "./LoginPage.module.css";

const IS_DEV =
  window.location.hostname === "localhost" ||
  window.location.hostname === "127.0.0.1";

export default function LoginPage({ onAuth }) {
  const widgetRef = useRef(null);

  const handleDevLogin = async () => {
    try {
      const res = await devLogin();
      sessionStorage.setItem("access_token", res.data.access);
      onAuth();
    } catch (e) {
      alert("Dev login xatosi: backend DEBUG=True ekanini tekshiring");
      console.error(e);
    }
  };

  useEffect(() => {
    if (!widgetRef.current || widgetRef.current.childNodes.length > 0) return;

    const script = document.createElement("script");
    script.src = "https://telegram.org/js/telegram-widget.js?22";
    script.setAttribute("data-telegram-login", import.meta.env.VITE_BOT_USERNAME || "your_bot");
    script.setAttribute("data-size", "large");
    script.setAttribute("data-radius", "8");
    script.setAttribute("data-onauth", "onTelegramAuth(user)");
    script.setAttribute("data-request-access", "write");
    script.async = true;
    widgetRef.current.appendChild(script);

    window.onTelegramAuth = async (user) => {
      try {
        const res = await authTelegram(null);
        // Login Widget uchun widget_data yuboramiz
        const res2 = await fetch("/api/auth/telegram/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ widget_data: user }),
        });
        const data = await res2.json();
        if (data.access) {
          sessionStorage.setItem("access_token", data.access);
          onAuth();
        }
      } catch (e) {
        console.error("Auth xatosi:", e);
      }
    };
  }, []);

  return (
    <div className={styles.page}>
      <div className={styles.card}>
        <div className={styles.logo}>🚛</div>
        <h1 className={styles.title}>Yuk Agregatori</h1>
        <p className={styles.subtitle}>
          O'zbekiston bo'ylab yuk e'lonlarini real vaqtda kuzating
        </p>
        <div className={styles.features}>
          <div className={styles.feature}>📦 100+ Telegram guruhidan e'lonlar</div>
          <div className={styles.feature}>🔍 AI orqali aqlli qidiruv</div>
          <div className={styles.feature}>⚡ Real vaqt yangilanish</div>
        </div>
        <div className={styles.widgetWrap} ref={widgetRef} />
        <p className={styles.hint}>Telegram orqali kirish xavfsiz va tez</p>

        {IS_DEV && (
          <>
            <div className={styles.devDivider}>— yoki —</div>
            <button className={styles.devBtn} onClick={handleDevLogin}>
              🛠 Dev login (faqat test uchun)
            </button>
          </>
        )}
      </div>
    </div>
  );
}
