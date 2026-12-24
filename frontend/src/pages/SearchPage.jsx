import { useState, useCallback, useRef } from "react";
import { searchCargo } from "../api/client";
import FilterPanel from "../components/FilterPanel";
import CargoCard from "../components/CargoCard";
import AISearchBar from "../components/AISearchBar";
import styles from "./SearchPage.module.css";

const EMPTY_FILTERS = {
  origin: "", destination: "", cargo_type: "",
  vehicle_type: "", min_weight: "", max_weight: "", _weightLabel: "",
};

export default function SearchPage() {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [results, setResults] = useState([]);
  const [count, setCount] = useState(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [hasMore, setHasMore] = useState(false);
  const [searched, setSearched] = useState(false);
  const [tab, setTab] = useState("filter");
  const PAGE_SIZE = 20;

  const doSearch = useCallback(async (pageNum = 1) => {
    setLoading(true);
    try {
      const params = {
        origin: filters.origin || undefined,
        destination: filters.destination || undefined,
        cargo_type: filters.cargo_type || undefined,
        vehicle_type: filters.vehicle_type || undefined,
        min_weight: filters.min_weight || undefined,
        max_weight: filters.max_weight || undefined,
        page: pageNum,
        page_size: PAGE_SIZE,
      };
      const res = await searchCargo(params);
      const data = res.data;
      const items = data.results || data;
      const total = data.count ?? items.length;

      if (pageNum === 1) {
        setResults(items);
      } else {
        setResults((prev) => [...prev, ...items]);
      }
      setCount(total);
      setHasMore(pageNum * PAGE_SIZE < total);
      setPage(pageNum);
      setSearched(true);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  const handleSearch = () => doSearch(1);
  const loadMore = () => doSearch(page + 1);

  const handleAIResults = (items, total) => {
    setResults(items);
    setCount(total);
    setHasMore(false);
    setSearched(true);
  };

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div className={styles.logo}>🚛 Yuk Agregatori</div>
        <p className={styles.tagline}>Real vaqt yuk e'lonlari</p>
      </header>

      <div className={styles.layout}>
        <aside className={styles.sidebar}>
          <div className={styles.tabs}>
            <button
              className={`${styles.tab} ${tab === "filter" ? styles.tabActive : ""}`}
              onClick={() => setTab("filter")}
            >🎯 Filter</button>
            <button
              className={`${styles.tab} ${tab === "ai" ? styles.tabActive : ""}`}
              onClick={() => setTab("ai")}
            >🤖 AI Qidiruv</button>
          </div>

          {tab === "filter" ? (
            <FilterPanel
              filters={filters}
              onChange={setFilters}
              onSearch={handleSearch}
              loading={loading}
            />
          ) : (
            <div className={styles.aiWrap}>
              <AISearchBar onResults={handleAIResults} />
            </div>
          )}
        </aside>

        <main className={styles.main}>
          {!searched && !loading && (
            <div className={styles.empty}>
              <div className={styles.emptyIcon}>📦</div>
              <h2>Qidiruvni boshlang</h2>
              <p>Chap tomondagi filterlarni to'ldirib "Qidirish" tugmasini bosing yoki AI orqali erkin matn yozing.</p>
            </div>
          )}

          {searched && (
            <div className={styles.resultsHeader}>
              <span className={styles.resultCount}>
                {count !== null ? `${count} ta e'lon topildi` : "Qidirilmoqda..."}
              </span>
            </div>
          )}

          {results.length === 0 && searched && !loading && (
            <div className={styles.noResults}>
              <div className={styles.emptyIcon}>😔</div>
              <h3>Natija topilmadi</h3>
              <p>Boshqa filterlar yoki so'z bilan qidirib ko'ring.</p>
            </div>
          )}

          <div className={styles.cardGrid}>
            {results.map((cargo) => (
              <CargoCard key={cargo.id} cargo={cargo} />
            ))}
          </div>

          {loading && (
            <div className={styles.loadingWrap}>
              <span className="spinner" />
            </div>
          )}

          {hasMore && !loading && (
            <button className={`btn-secondary ${styles.loadMoreBtn}`} onClick={loadMore}>
              Ko'proq ko'rsatish ({results.length}/{count})
            </button>
          )}
        </main>
      </div>
    </div>
  );
}
