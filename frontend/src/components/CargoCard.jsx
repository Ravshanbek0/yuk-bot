import { Link } from "react-router-dom";
import styles from "./CargoCard.module.css";

// Yopishib qolgan telefon raqamlarini ajratib formatlaydi
function formatPhones(contact) {
  if (!contact) return [];
  const phones = [];
  for (const part of String(contact).split(/[^\d+]+/)) {
    let digits = part.replace(/\D/g, "");
    while (digits.length >= 9) {
      const d = digits.slice(-9);
      phones.push(`+998 ${d.slice(0, 2)} ${d.slice(2, 5)} ${d.slice(5, 7)} ${d.slice(7, 9)}`);
      digits = digits.slice(0, -9);
    }
  }
  return [...new Set(phones)];
}

export default function CargoCard({ cargo }) {
  const {
    id, origin_region, destination_region, cargo_type,
    cargo_weight_kg, vehicle_type, price, contact_info, time_ago,
  } = cargo;

  const weight = cargo_weight_kg
    ? cargo_weight_kg >= 1000
      ? `${(cargo_weight_kg / 1000).toFixed(1)} t`
      : `${cargo_weight_kg} kg`
    : null;

  const phones = formatPhones(contact_info);

  return (
    <div className={styles.card}>
      <div className={styles.route}>
        <span className={styles.city}>{origin_region || "—"}</span>
        <span className={styles.arrow}>→</span>
        <span className={styles.city}>{destination_region || "—"}</span>
      </div>

      <div className={styles.tags}>
        {cargo_type && <span className="tag">📦 {cargo_type}</span>}
        {weight && <span className="tag">⚖️ {weight}</span>}
        {vehicle_type && <span className="tag">🚛 {vehicle_type}</span>}
      </div>

      <div className={styles.bottom}>
        <div className={styles.meta}>
          <span className={styles.price}>💰 {price || "Kelishiladi"}</span>
          {time_ago && <span className={styles.time}>🕐 {time_ago} oldin</span>}
        </div>
        <div className={styles.actions}>
          {phones.length > 0 && (
            <a
              href={`tel:${phones[0].replace(/\s/g, "")}`}
              className={styles.contactBtn}
              onClick={(e) => e.stopPropagation()}
            >
              📞 {phones.join(", ")}
            </a>
          )}
          <Link to={`/cargo/${id}`} className={styles.detailLink}>
            Batafsil →
          </Link>
        </div>
      </div>
    </div>
  );
}
