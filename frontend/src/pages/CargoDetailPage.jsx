import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getCargoDetail } from "../api/client";
import styles from "./CargoDetailPage.module.css";

export default function CargoDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [cargo, setCargo] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getCargoDetail(id)
      .then((res) => setCargo(res.data))
      .catch(() => navigate("/"))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className={styles.center}>
        <span className="spinner" style={{ width: 32, height: 32, borderWidth: 3 }} />
      </div>
    );
  }

  if (!cargo) return null;

  const weight = cargo.cargo_weight_kg
    ? cargo.cargo_weight_kg >= 1000
      ? `${(cargo.cargo_weight_kg / 1000).toFixed(1)} tonna`
      : `${cargo.cargo_weight_kg} kg`
    : "Ko'rsatilmagan";

  return (
    <div className={styles.page}>
      <div className={styles.container}>
        <button className={styles.back} onClick={() => navigate(-1)}>← Orqaga</button>

        <div className={styles.card}>
          <div className={styles.route}>
            <span className={styles.city}>{cargo.origin_region || "—"}</span>
            <span className={styles.arrow}>→</span>
            <span className={styles.city}>{cargo.destination_region || "—"}</span>
          </div>

          <div className={styles.grid}>
            <InfoRow icon="📦" label="Yuk turi" value={cargo.cargo_type} />
            <InfoRow icon="⚖️" label="Og'irlik" value={weight} />
            {cargo.cargo_volume_m3 && <InfoRow icon="📐" label="Hajm" value={`${cargo.cargo_volume_m3} m³`} />}
            <InfoRow icon="🚛" label="Mashina turi" value={cargo.vehicle_type} />
            <InfoRow icon="💰" label="Narx" value={cargo.price} />
            <InfoRow icon="📞" label="Kontakt" value={cargo.contact_info} isPhone />
            <InfoRow icon="🕐" label="Joylashtirilgan" value={cargo.time_ago ? `${cargo.time_ago} oldin` : null} />
            {cargo.source_title && <InfoRow icon="📢" label="Manba" value={cargo.source_title} />}
          </div>

          {cargo.raw_text && (
            <div className={styles.rawSection}>
              <h3 className={styles.rawTitle}>📄 To'liq matn</h3>
              <pre className={styles.rawText}>{cargo.raw_text}</pre>
            </div>
          )}

          {cargo.contact_info && (
            <a href={`tel:${cargo.contact_info}`} className={styles.callBtn}>
              📞 Bog'lanish: {cargo.contact_info}
            </a>
          )}
        </div>
      </div>
    </div>
  );
}

function InfoRow({ icon, label, value, isPhone }) {
  if (!value) return null;
  return (
    <div className={styles.row}>
      <span className={styles.rowIcon}>{icon}</span>
      <span className={styles.rowLabel}>{label}</span>
      {isPhone ? (
        <a href={`tel:${value}`} className={styles.rowPhone}>{value}</a>
      ) : (
        <span className={styles.rowValue}>{value}</span>
      )}
    </div>
  );
}
