import { Component, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowDown, ArrowUpRight, ChevronRight, Layers3, Orbit, RefreshCw } from "lucide-react";
import { getFamilies, getProducts } from "./api";

const INNER_RING_GROUP = "deeplabs presents";
const HEX_COLOR_RE = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;

function safeColor(value, fallback) {
  return typeof value === "string" && HEX_COLOR_RE.test(value.trim()) ? value.trim() : fallback;
}

function getOfferings(family) {
  return Array.isArray(family?.offerings) ? family.offerings : [];
}

function padTwo(value) {
  return String(Math.max(0, value)).padStart(2, "0");
}

function prefersReducedMotion() {
  if (typeof window === "undefined" || !window.matchMedia) return false;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function isInnerOrbitGroup(group) {
  return typeof group === "string" && group.trim().toLowerCase() === INNER_RING_GROUP;
}

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      message: error?.message || "Something went wrong while rendering Lab360 Explorer."
    };
  }

  render() {
    if (this.state.hasError) {
      return (
        <main className="app-state">
          <div className="state-card error-state" role="alert">
            <p>{this.state.message}</p>
            <button
              type="button"
              className="retry-button"
              onClick={() => window.location.reload()}
            >
              <RefreshCw size={15} aria-hidden="true" /> Reload page
            </button>
          </div>
        </main>
      );
    }
    return this.props.children;
  }
}

function LoadingState({ label }) {
  return (
    <div className="state-card" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

function ErrorState({ message, onRetry, compact = false }) {
  return (
    <div className={`state-card error-state ${compact ? "state-card-compact" : ""}`} role="alert">
      <p>{message}</p>
      <button type="button" className="retry-button" onClick={onRetry}>
        <RefreshCw size={15} aria-hidden="true" /> Try again
      </button>
    </div>
  );
}

function App() {
  const [families, setFamilies] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [productsError, setProductsError] = useState("");
  const [activeFamilyId, setActiveFamilyId] = useState(null);
  const [activeOfferingId, setActiveOfferingId] = useState(null);
  const [activeProductId, setActiveProductId] = useState(null);

  const explorerAbortRef = useRef(null);
  const productsAbortRef = useRef(null);
  const activeFamilyIdRef = useRef(null);
  const tabRefs = useRef(new Map());

  useEffect(() => {
    activeFamilyIdRef.current = activeFamilyId;
  }, [activeFamilyId]);

  const loadExplorer = useCallback(async () => {
    explorerAbortRef.current?.abort();
    const controller = new AbortController();
    explorerAbortRef.current = controller;

    setLoading(true);
    setError("");
    setProductsError("");

    try {
      const [familiesResult, productsResult] = await Promise.allSettled([
        getFamilies({ signal: controller.signal }),
        getProducts({ signal: controller.signal })
      ]);

      if (controller.signal.aborted) return;

      if (familiesResult.status === "rejected") {
        if (familiesResult.reason?.name !== "AbortError") {
          setError(familiesResult.reason?.message || "Unable to load Lab360 families.");
        }
        return;
      }

      const familyData = familiesResult.value;
      setFamilies(familyData);

      const resolvedFamily =
        familyData.find((item) => item.id === activeFamilyIdRef.current) || familyData[0] || null;
      const nextOfferings = getOfferings(resolvedFamily);
      setActiveFamilyId(resolvedFamily?.id ?? null);
      setActiveOfferingId((current) =>
        nextOfferings.some((item) => item.id === current)
          ? current
          : (nextOfferings[0]?.id ?? null)
      );

      if (productsResult.status === "fulfilled") {
        const productData = productsResult.value;
        setProducts(productData);
        setActiveProductId((current) =>
          productData.some((item) => item.id === current)
            ? current
            : (productData[0]?.id ?? null)
        );
      } else if (productsResult.reason?.name !== "AbortError") {
        setProducts([]);
        setActiveProductId(null);
        setProductsError(productsResult.reason?.message || "Unable to load Lab360 products.");
      }
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }, []);

  const retryProducts = useCallback(async () => {
    productsAbortRef.current?.abort();
    const controller = new AbortController();
    productsAbortRef.current = controller;

    setProductsError("");
    try {
      const productData = await getProducts({ signal: controller.signal });
      if (controller.signal.aborted) return;
      setProducts(productData);
      setActiveProductId((current) =>
        productData.some((item) => item.id === current)
          ? current
          : (productData[0]?.id ?? null)
      );
    } catch (err) {
      if (err?.name !== "AbortError" && !controller.signal.aborted) {
        setProductsError(err?.message || "Unable to load Lab360 products.");
      }
    }
  }, []);

  useEffect(() => {
    loadExplorer();
    return () => {
      explorerAbortRef.current?.abort();
      productsAbortRef.current?.abort();
    };
  }, [loadExplorer]);

  const rawFamilyIndex = families.findIndex((item) => item.id === activeFamilyId);
  const safeFamilyIndex = rawFamilyIndex >= 0 ? rawFamilyIndex : 0;
  const family = families[safeFamilyIndex] || null;
  const offerings = getOfferings(family);
  const rawOfferingIndex = offerings.findIndex((item) => item.id === activeOfferingId);
  const safeOfferingIndex = rawOfferingIndex >= 0 ? rawOfferingIndex : 0;
  const activeOffering = offerings[safeOfferingIndex] || null;

  const rawProductIndex = products.findIndex((item) => item.id === activeProductId);
  const safeProductIndex = rawProductIndex >= 0 ? rawProductIndex : 0;
  const product = products[safeProductIndex] || null;

  const positions = useMemo(
    () =>
      families.map((item, index) => {
        const angle = ((-90 + index * (360 / Math.max(families.length, 1))) * Math.PI) / 180;
        return {
          left: 50 + Math.cos(angle) * 37,
          top: 50 + Math.sin(angle) * 37,
          item
        };
      }),
    [families]
  );

  const orbitNodes = useMemo(() => {
    const innerItems = [];
    const outerItems = [];

    for (const item of products) {
      if (isInnerOrbitGroup(item.group)) {
        innerItems.push(item);
      } else {
        outerItems.push(item);
      }
    }

    const layoutRing = (items, radius, offsetDeg) =>
      items.map((item, index) => {
        const angle =
          ((-90 + index * (360 / Math.max(items.length, 1)) + offsetDeg) * Math.PI) / 180;
        return {
          item,
          left: 50 + Math.cos(angle) * radius,
          top: 50 + Math.sin(angle) * radius,
          ring: radius === 28 ? "inner" : "outer"
        };
      });

    return [...layoutRing(innerItems, 28, 0), ...layoutRing(outerItems, 43, 60)];
  }, [products]);

  const hasOuterProducts = useMemo(
    () => products.some((item) => !isInnerOrbitGroup(item.group)),
    [products]
  );

  function chooseFamily(item, { focusTab = false } = {}) {
    setActiveFamilyId(item.id);
    const nextOfferings = getOfferings(item);
    setActiveOfferingId(nextOfferings[0]?.id ?? null);
    if (focusTab) {
      const btn = tabRefs.current.get(item.id);
      btn?.focus({ preventScroll: true });
    }
  }

  function moveFamily(direction, { focusTab = false } = {}) {
    if (!families.length) return;
    const next = (safeFamilyIndex + direction + families.length) % families.length;
    chooseFamily(families[next], { focusTab });
  }

  function handleTabKeyDown(event) {
    if (!families.length) return;
    if (event.key === "ArrowRight") {
      event.preventDefault();
      moveFamily(1, { focusTab: true });
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      moveFamily(-1, { focusTab: true });
    } else if (event.key === "Home") {
      event.preventDefault();
      chooseFamily(families[0], { focusTab: true });
    } else if (event.key === "End") {
      event.preventDefault();
      chooseFamily(families[families.length - 1], { focusTab: true });
    }
  }

  function moveProduct(direction) {
    if (!products.length) return;
    const next = (safeProductIndex + direction + products.length) % products.length;
    setActiveProductId(products[next].id);
  }

  function handleHeroNodeClick(item) {
    chooseFamily(item);
    const section = document.getElementById("explore");
    if (section) {
      section.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth" });
    }
  }

  if (loading) {
    return (
      <main className="app-state">
        <LoadingState label="Loading Lab360 ecosystem…" />
      </main>
    );
  }

  if (error) {
    return (
      <main className="app-state">
        <ErrorState message={error} onRetry={loadExplorer} />
      </main>
    );
  }

  if (!families.length) {
    return (
      <main className="app-state">
        <ErrorState message="The API returned no Lab360 families." onRetry={loadExplorer} />
      </main>
    );
  }

  const activeFamilyColor = safeColor(family?.color, "#5b8cff");
  const activeFamilyDark = safeColor(family?.darkColor, activeFamilyColor);
  const activeFamilyName = family?.name || "Family";
  const activeTabId = `family-tab-${family?.id}`;
  const activePanelId = `family-panel-${family?.id}`;

  return (
    <main>
      <header className="topbar">
        <a className="brand" href="#top" aria-label="Lab360 home">
          DEEPLABS
          <span className="brand-mark" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        </a>
        <span className="top-label">LAB360 / INTERACTIVE EXPLORER</span>
        <a className="top-link" href="#explore">
          Explore the platform <ArrowUpRight size={15} aria-hidden="true" />
        </a>
      </header>

      <section className="hero" id="top">
        <div className="hero-copy">
          <p className="eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            ONE PLATFORM · {families.length} {families.length === 1 ? "FAMILY" : "FAMILIES"}
          </p>
          <h1>
            Explore the
            <br />
            <em>Lab360</em> ecosystem.
          </h1>
          <p className="hero-lede">
            Explore connected Lab360 families, capabilities and offerings through one interactive
            platform.
          </p>
          <a className="scroll-link" href="#explore">
            Discover the families <ArrowDown size={15} aria-hidden="true" />
          </a>
        </div>

        <div className="hero-visual" aria-label="Lab360 families arranged around a shared platform">
          <div className="hero-grid" aria-hidden="true" />
          <div className="orbit-glow" aria-hidden="true" />
          <div className="hero-orbit orbit-one" aria-hidden="true" />
          <div className="hero-orbit orbit-two" aria-hidden="true" />
          <div className="hero-core" aria-hidden="true">
            <span>LAB</span>
            <b>360</b>
            <small>ONE PLATFORM</small>
          </div>
          {positions.map(({ item, left, top }) => {
            const isActive = family?.id === item.id;
            return (
              <button
                key={item.id}
                type="button"
                className={`hero-node ${isActive ? "chosen" : ""}`}
                style={{
                  left: `${left}%`,
                  top: `${top}%`,
                  "--family": safeColor(item.color, "#5b8cff")
                }}
                onClick={() => handleHeroNodeClick(item)}
                aria-label={`Explore ${item.name}`}
                aria-pressed={isActive}
              >
                <span className="node-dot" aria-hidden="true" />
                <span>{item.shortName || item.name}</span>
              </button>
            );
          })}
          <div className="orbit-caption">
            <span aria-hidden="true" /> HUMAN INTELLIGENCE + AI EXECUTION
          </div>
        </div>
      </section>

      <section className="explorer section-wrap" id="explore">
        <div className="section-heading">
          <div>
            <p className="eyebrow">LAB360 FAMILIES</p>
            <h2>
              Choose a family.
              <br />
              <em>Go deeper.</em>
            </h2>
          </div>
          <p className="section-intro">
            Select a family to explore its purpose and the offerings connected to it.
          </p>
        </div>

        <div className="family-tabs" role="tablist" aria-label="Lab360 families">
          {families.map((item, index) => {
            const isActive = family?.id === item.id;
            const itemOfferings = getOfferings(item);
            return (
              <button
                key={item.id}
                ref={(el) => {
                  if (el) {
                    tabRefs.current.set(item.id, el);
                  } else {
                    tabRefs.current.delete(item.id);
                  }
                }}
                id={`family-tab-${item.id}`}
                type="button"
                role="tab"
                aria-selected={isActive}
                aria-controls={`family-panel-${item.id}`}
                tabIndex={isActive ? 0 : -1}
                className={isActive ? "active" : ""}
                style={{ "--family": safeColor(item.color, "#5b8cff") }}
                onClick={() => chooseFamily(item)}
                onKeyDown={handleTabKeyDown}
              >
                <span className="tab-letter" aria-hidden="true">
                  {item.letter || String(index + 1)}
                </span>
                <span className="tab-copy">
                  <b>{item.name}</b>
                  <small>{padTwo(itemOfferings.length)} OFFERINGS</small>
                </span>
                <ChevronRight className="tab-arrow" size={17} aria-hidden="true" />
              </button>
            );
          })}
        </div>

        {family && (
          <div
            id={activePanelId}
            role="tabpanel"
            aria-labelledby={activeTabId}
            className="family-detail"
            style={{
              "--family": activeFamilyColor,
              "--family-dark": activeFamilyDark
            }}
          >
            <div className="family-overview">
              <div className="family-number">
                {padTwo(safeFamilyIndex + 1)} <span>/ {padTwo(families.length)}</span>
              </div>
              <div className="family-symbol" aria-hidden="true">
                {family.letter || activeFamilyName[0]}
              </div>
              <p className="family-kicker">LAB360 FAMILY</p>
              <h3>{activeFamilyName}</h3>
              {family.intro && <p>{family.intro}</p>}
              <div className="family-count">
                <Layers3 size={16} aria-hidden="true" />
                <b>{offerings.length}</b> associated{" "}
                {offerings.length === 1 ? "offering" : "offerings"}
              </div>
            </div>

            <div className="offering-panel">
              <div className="panel-top">
                <span>EXPLORE OFFERINGS</span>
                <span>
                  {offerings.length ? padTwo(safeOfferingIndex + 1) : "00"} /{" "}
                  {padTwo(offerings.length)}
                </span>
              </div>

              {offerings.length > 0 ? (
                <>
                  <div className="offering-list">
                    {offerings.map((item, index) => {
                      const isSelected = activeOffering?.id === item.id;
                      return (
                        <button
                          key={item.id}
                          type="button"
                          className={isSelected ? "selected" : ""}
                          onClick={() => setActiveOfferingId(item.id)}
                          aria-pressed={isSelected}
                        >
                          <span className="offering-index">{padTwo(index + 1)}</span>
                          <b>{item.name}</b>
                          <ChevronRight size={17} aria-hidden="true" />
                        </button>
                      );
                    })}
                  </div>

                  {activeOffering && (
                    <article className="offering-detail" aria-live="polite">
                      <span className="detail-label">SELECTED OFFERING</span>
                      <h4>{activeOffering.name}</h4>
                      {activeOffering.description && <p>{activeOffering.description}</p>}
                      <span className="detail-line" aria-hidden="true" />
                      <span className="detail-family">
                        <i aria-hidden="true" /> PART OF {activeFamilyName.toUpperCase()}
                      </span>
                    </article>
                  )}
                </>
              ) : (
                <div className="empty-offerings">
                  <p>No offerings are currently published for this family.</p>
                </div>
              )}
            </div>
          </div>
        )}

        <div className="family-pagination">
          <span>
            FAMILY {padTwo(safeFamilyIndex + 1)} OF {padTwo(families.length)}
          </span>
          <div className="pagination-track" aria-hidden="true">
            <i style={{ width: `${((safeFamilyIndex + 1) / families.length) * 100}%` }} />
          </div>
          <div className="pagination-actions">
            <button type="button" onClick={() => moveFamily(-1)} aria-label="Previous family">
              <span aria-hidden="true">←</span>
            </button>
            <button type="button" onClick={() => moveFamily(1)} aria-label="Next family">
              <span aria-hidden="true">→</span>
            </button>
          </div>
        </div>
      </section>

      {(products.length > 0 || productsError) && (
        <section className="orbit-section">
          <div className="section-wrap">
            <div className="section-heading orbit-heading">
              <div>
                <p className="eyebrow">THE WIDER ECOSYSTEM</p>
                <h2>
                  Products in
                  <br />
                  <em>one orbit.</em>
                </h2>
              </div>
              <p className="section-intro">
                Explore the wider Lab360 ecosystem and its associated products and client offerings.
              </p>
            </div>

            {productsError ? (
              <ErrorState message={productsError} onRetry={retryProducts} compact />
            ) : (
              <>
                <div className="product-explorer">
                  <div className="product-orbit">
                    <div className="product-ring ring-inner" aria-hidden="true" />
                    <div className="product-ring ring-outer" aria-hidden="true" />
                    <div className="product-core" aria-hidden="true">
                      <Orbit size={25} />
                      <b>
                        LAB
                        <br />
                        360
                      </b>
                    </div>
                    {orbitNodes.map(({ item, left, top, ring }) => {
                      const isActive = product?.id === item.id;
                      return (
                        <button
                          key={item.id}
                          type="button"
                          className={`product-node product-node-${ring} ${isActive ? "active" : ""}`}
                          style={{
                            left: `${left}%`,
                            top: `${top}%`,
                            "--node": safeColor(item.color, "#7f8fae")
                          }}
                          onClick={() => setActiveProductId(item.id)}
                          aria-pressed={isActive}
                        >
                          <i aria-hidden="true" />
                          {item.name}
                        </button>
                      );
                    })}
                  </div>

                  {product && (
                    <article className="product-card" aria-live="polite">
                      <div className="product-card-top">
                        {product.group ? (
                          <span className="product-group">
                            <i aria-hidden="true" /> {product.group}
                          </span>
                        ) : (
                          <span />
                        )}
                        <span className="product-count">
                          PRODUCT {padTwo(safeProductIndex + 1)} / {padTwo(products.length)}
                        </span>
                      </div>
                      <h3>{product.name}</h3>
                      {product.description && <p>{product.description}</p>}
                      {product.status && <span className="product-status">{product.status}</span>}
                      <div className="product-controls">
                        <button type="button" onClick={() => moveProduct(-1)}>
                          <span aria-hidden="true">←</span> Previous
                        </button>
                        <button type="button" onClick={() => moveProduct(1)}>
                          Next product <span aria-hidden="true">→</span>
                        </button>
                      </div>
                    </article>
                  )}
                </div>

                <div className="orbit-legend">
                  <span>
                    <i className="solid" aria-hidden="true" /> DEEPLABS PRESENTS
                  </span>
                  {hasOuterProducts && (
                    <span>
                      <i aria-hidden="true" /> FUELLING DEEPLABS
                    </span>
                  )}
                </div>
              </>
            )}
          </div>
        </section>
      )}

      <footer>
        <div className="section-wrap footer-inner">
          <a className="brand" href="#top" aria-label="Lab360 home">
            DEEPLABS
            <span className="brand-mark" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
          </a>
          <p>Purpose Driven Innovation.</p>
          <span>LAB360 INTERACTIVE EXPLORER · POC</span>
        </div>
      </footer>
    </main>
  );
}

export default App;
