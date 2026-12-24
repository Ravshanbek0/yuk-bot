import { useState, useEffect } from "react";
import {
  getOriginRegions,
  getDestinationRegions,
  getCargoTypes,
  getVehicleTypes,
} from "../api/client";
import styles from "./FilterPanel.module.css";

const WEIGHT_OPTIONS = [
  { label: "Barchasi", min: "", max: "" },
  { label: "0–5 t", min: "0", max: "5000" },
  { label: "5–10 t", min: "5000", max: "10000" },
  { label: "10–20 t", min: "10000", max: "20000" },
  { label: "20+ t", min: "20000", max: "" },
];

export default function FilterPanel({ filters, onChange, onSearch, loading }) {
  const [origins, setOrigins] = useState([]);
  const [destinations, setDestinations] = useState([]);
  const [cargoTypes, setCargoTypes] = useState([]);
  const [vehicleTypes, setVehicleTypes] = useState([]);

  // 1-bosqich: mavjud yuklardagi jo'natish regionlari
  useEffect(() => {
    getOriginRegions().then((r) => setOrigins(r.data || []));
  }, []);

  // 2-bosqich: origin tanlanganda — o'sha yo'nalishdagi manzillar
  useEffect(() => {
    getDestinationRegions(filters.origin || "").then((r) => setDestinations(r.data || []));
  }, [filters.origin]);

  // 3-bosqich: origin+destination bo'yicha mavjud yuk turlari
  useEffect(() => {
    getCargoTypes(filters.origin || "", filters.destination || "").then((r) =>
      setCargoTypes(r.data || [])
    );
  }, [filters.origin, filters.destination]);

  // 4-bosqich: yo'nalish+yuk turi bo'yicha mavjud mashina turlari
  useEffect(() => {
    getVehicleTypes(filters.origin || "", filters.destination || "", filters.cargo_type || "").then(
      (r) => setVehicleTypes(r.data || [])
    );
  }, [filters.origin, filters.destination, filters.cargo_type]);

  // Yuqori bosqich o'zgarganda quyi tanlovlarni tozalaymiz (natija topilmadi bo'lmasligi uchun)
  const setOrigin = (e) =>
    onChange({ ...filters, origin: e.target.value, destination: "", cargo_type: "", vehicle_type: "" });
  const setDestination = (e) =>
    onChange({ ...filters, destination: e.target.value, cargo_type: "", vehicle_type: "" });
  const setCargoType = (e) =>
    onChange({ ...filters, cargo_type: e.target.value, vehicle_type: "" });
  const setVehicleType = (e) => onChange({ ...filters, vehicle_type: e.target.value });

  const setWeight = (opt) =>
    onChange({ ...filters, min_weight: opt.min, max_weight: opt.max, _weightLabel: opt.label });

  const activeWeight = filters._weightLabel || "Barchasi";

  const handleSubmit = (e) => {
    e.preventDefault();
    onSearch();
  };

  const reset = () =>
    onChange({ origin: "", destination: "", cargo_type: "", vehicle_type: "", min_weight: "", max_weight: "", _weightLabel: "" });

  return (
    <form className={styles.panel} onSubmit={handleSubmit}>
      <div className={styles.header}>
        <h2 className={styles.title}>🔎 Filterlar</h2>
        <button type="button" className={styles.resetBtn} onClick={reset}>Tozalash</button>
      </div>

      <div className={styles.field}>
        <label className={styles.label}>📍 Qayerdan</label>
        <select value={filters.origin} onChange={setOrigin}>
          <option value="">Barcha regionlar</option>
          {origins.map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
      </div>

      <div className={styles.field}>
        <label className={styles.label}>📍 Qayerga</label>
        <select value={filters.destination} onChange={setDestination}>
          <option value="">
            {filters.origin ? "Mavjud manzillar" : "Barcha regionlar"}
          </option>
          {destinations.map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
      </div>

      <div className={styles.field}>
        <label className={styles.label}>🏷 Yuk turi</label>
        <select value={filters.cargo_type} onChange={setCargoType}>
          <option value="">Barcha turlar</option>
          {cargoTypes.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      <div className={styles.field}>
        <label className={styles.label}>🚛 Mashina turi</label>
        <select value={filters.vehicle_type} onChange={setVehicleType}>
          <option value="">Barcha mashinalar</option>
          {vehicleTypes.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      <div className={styles.field}>
        <label className={styles.label}>⚖️ Og'irlik</label>
        <div className={styles.weightGrid}>
          {WEIGHT_OPTIONS.map((opt) => (
            <button
              key={opt.label}
              type="button"
              className={`${styles.weightBtn} ${activeWeight === opt.label ? styles.weightActive : ""}`}
              onClick={() => setWeight(opt)}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      <button type="submit" className={`btn-primary ${styles.searchBtn}`} disabled={loading}>
        {loading ? <span className="spinner" /> : "Qidirish"}
      </button>
    </form>
  );
}
