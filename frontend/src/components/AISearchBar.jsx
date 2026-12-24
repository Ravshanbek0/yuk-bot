import { useState } from "react";
import { aiSearchCargo } from "../api/client";
import styles from "./AISearchBar.module.css";

export default function AISearchBar({ onResults }) {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [parsedFilters, setParsedFilters] = useState(null);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setLoading(true);
    try {
      const res = await aiSearchCargo(text);
      setParsedFilters(res.data.parsed_filters);
      onResults(res.data.results, res.data.results_count);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={styles.wrap}>
      <form className={styles.form} onSubmit={handleSearch}>
        <input
          type="text"
          className={styles.input}
          placeholder='Masalan: "Toshkentdan Buxoroga 15 tonna sement, tent kerak"'
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <button type="submit" className={styles.btn} disabled={loading || !text.trim()}>
          {loading ? <span className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} /> : "🤖 AI Qidirish"}
        </button>
      </form>
      {parsedFilters && (
        <div className={styles.parsed}>
          <span className={styles.parsedLabel}>Aniqlandi:</span>
          {parsedFilters.origin_region && <span className="tag">📍 {parsedFilters.origin_region}</span>}
          {parsedFilters.destination_region && <span className="tag">→ {parsedFilters.destination_region}</span>}
          {parsedFilters.cargo_type && <span className="tag">📦 {parsedFilters.cargo_type}</span>}
          {parsedFilters.vehicle_type && <span className="tag">🚛 {parsedFilters.vehicle_type}</span>}
          {parsedFilters.min_weight && (
            <span className="tag">⚖️ {(parsedFilters.min_weight / 1000).toFixed(0)}–{parsedFilters.max_weight ? (parsedFilters.max_weight / 1000).toFixed(0) : "∞"} t</span>
          )}
        </div>
      )}
    </div>
  );
}
