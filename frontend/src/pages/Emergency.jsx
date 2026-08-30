import { useState, useEffect, useCallback } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { speakText, stopSpeaking, isSpeaking } from "../utils/speechUtils";

export default function Emergency() {
  const { user } = useAuth();
  const preferredLang = user?.preferred_language || "Hindi";

  // Data state
  const [hotlines, setHotlines] = useState([]);
  const [protocols, setProtocols] = useState([]);
  const [facilities, setFacilities] = useState([]);
  const [districts, setDistricts] = useState([]);

  // UI state
  const [selectedProtocolId, setSelectedProtocolId] = useState("snakebite");
  const [selectedDistrict, setSelectedDistrict] = useState("");
  const [selectedType, setSelectedType] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [userCoords, setUserCoords] = useState(null);
  const [locating, setLocating] = useState(false);
  const [locError, setLocError] = useState("");
  const [loading, setLoading] = useState(true);
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const [copiedId, setCopiedId] = useState(null);

  // Load initial data
  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true);
        const [hotlineRes, protoRes, facRes] = await Promise.all([
          api.getEmergencyHotlines(),
          api.getFirstAidProtocols(),
          api.getNearbyFacilities(),
        ]);
        setHotlines(hotlineRes.hotlines || []);
        setProtocols(protoRes.protocols || []);
        setFacilities(facRes.facilities || []);
        setDistricts(facRes.districts || []);
      } catch (err) {
        console.error("Failed to load emergency data:", err);
      } finally {
        setLoading(false);
      }
    }
    loadData();

    return () => {
      stopSpeaking();
    };
  }, []);

  // Fetch facilities when filters or coordinates change
  const fetchFacilities = useCallback(async (coords = userCoords, dist = selectedDistrict, type = selectedType, search = searchQuery) => {
    try {
      const params = {};
      if (coords?.lat && coords?.lng) {
        params.lat = coords.lat;
        params.lng = coords.lng;
      }
      if (dist) params.district = dist;
      if (type) params.type = type;
      if (search) params.search = search;

      const res = await api.getNearbyFacilities(params);
      setFacilities(res.facilities || []);
    } catch (err) {
      console.error("Error filtering facilities:", err);
    }
  }, [userCoords, selectedDistrict, selectedType, searchQuery]);

  // Request browser geolocation
  const handleGetLocation = () => {
    if (!navigator.geolocation) {
      setLocError("Geolocation is not supported by your browser.");
      return;
    }

    setLocating(true);
    setLocError("");

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const coords = {
          lat: pos.coords.latitude,
          lng: pos.coords.longitude,
        };
        setUserCoords(coords);
        setLocating(false);
        fetchFacilities(coords);
      },
      (err) => {
        setLocating(false);
        if (err.code === 1) {
          setLocError("Location permission denied. Please allow access or select your district manually.");
        } else {
          setLocError("Unable to retrieve your location. Showing all regional facilities.");
        }
      },
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 60000 }
    );
  };

  // Filter change handlers
  const handleDistrictChange = (e) => {
    const val = e.target.value;
    setSelectedDistrict(val);
    fetchFacilities(userCoords, val, selectedType, searchQuery);
  };

  const handleTypeChange = (type) => {
    const val = selectedType === type ? "" : type;
    setSelectedType(val);
    fetchFacilities(userCoords, selectedDistrict, val, searchQuery);
  };

  const handleSearchChange = (e) => {
    const val = e.target.value;
    setSearchQuery(val);
    fetchFacilities(userCoords, selectedDistrict, selectedType, val);
  };

  // Active protocol
  const activeProtocol = protocols.find((p) => p.id === selectedProtocolId) || protocols[0];

  // Audio Playback
  const handleToggleAudio = () => {
    if (isPlayingAudio || isSpeaking()) {
      stopSpeaking();
      setIsPlayingAudio(false);
      return;
    }

    if (!activeProtocol) return;

    const script = `${activeProtocol.title}. ${activeProtocol.urgency}. ${activeProtocol.audio_script} ${activeProtocol.steps.join(". ")}`;

    setIsPlayingAudio(true);
    speakText(script, preferredLang, {
      rate: 0.88,
      onEnd: () => setIsPlayingAudio(false),
      onError: () => setIsPlayingAudio(false),
    });
  };

  const handleCopyAddress = (fac) => {
    const text = `${fac.name}, ${fac.address}, ${fac.district}, ${fac.state} (Phone: ${fac.phone})`;
    navigator.clipboard.writeText(text);
    setCopiedId(fac.id);
    setTimeout(() => setCopiedId(null), 2500);
  };

  return (
    <div className="emergency-page-container">
      {/* 🚨 Emergency Top Banner */}
      <header className="emergency-hero-banner">
        <div className="emergency-hero-content">
          <div className="emergency-pulse-indicator">
            <span className="live-dot"></span>
            <span>24/7 MEDICAL EMERGENCY SERVICES</span>
          </div>
          <h1 className="emergency-hero-title">Emergency Response & Health Centre Locator</h1>
          <p className="emergency-hero-subtitle">
            Immediate 1-tap toll-free ambulance lines, audio-narrated first aid protocols for rural emergencies, and location-based Primary Health Centre (PHC) finder.
          </p>
        </div>

        {/* Primary SOS Action Dial */}
        <div className="primary-sos-card">
          <div className="sos-badge">TOLL-FREE 24/7</div>
          <div className="sos-title-row">
            <span className="sos-large-icon">🚑</span>
            <div>
              <div className="sos-num">108</div>
              <div className="sos-sublabel">Ambulance & Emergency Response</div>
            </div>
          </div>
          <a href="tel:108" className="sos-call-primary-btn">
            <span>📞 Call 108 Ambulance Now</span>
          </a>
          <small className="sos-dispatch-note">Free across all Indian States • Onboard EMT</small>
        </div>
      </header>

      {/* Quick Emergency Hotlines Grid */}
      <section className="hotlines-section">
        <div className="section-header-compact">
          <h2>📞 National & State Emergency Helplines</h2>
          <span className="compact-note">Tap any card on mobile or desktop to dial immediately</span>
        </div>

        <div className="hotlines-grid">
          {hotlines.map((h) => (
            <a
              key={h.number}
              href={h.tel}
              className="hotline-card"
              style={{ "--card-accent": h.color }}
            >
              <div className="hotline-card-top">
                <span className="hotline-number">{h.number}</span>
                <span className="hotline-badge">{h.badge}</span>
              </div>
              <h3 className="hotline-label">{h.label}</h3>
              <p className="hotline-desc">{h.description}</p>
              <div className="hotline-call-action">
                <span>📞 Call {h.number}</span>
              </div>
            </a>
          ))}
        </div>
      </section>

      {/* Main Grid: First Aid Protocols & Facility Locator */}
      <div className="emergency-main-columns">
        {/* Left Column: Interactive First Aid Guidance */}
        <section className="first-aid-section">
          <div className="section-header-compact">
            <div>
              <h2>🩹 Step-by-Step First Aid Protocols</h2>
              <span className="compact-note">
                Evidence-based immediate life-support actions while waiting for medical dispatch
              </span>
            </div>
            {activeProtocol && (
              <button
                onClick={handleToggleAudio}
                className={`protocol-audio-btn ${isPlayingAudio ? "playing" : ""}`}
                title="Play audio guidance in your language"
              >
                <span className="audio-icon">{isPlayingAudio ? "⏹️" : "🔊"}</span>
                <span>{isPlayingAudio ? "Stop Audio" : `Listen (${preferredLang})`}</span>
              </button>
            )}
          </div>

          {/* Protocol Selector Tabs */}
          <div className="protocol-pills-bar">
            {protocols.map((proto) => (
              <button
                key={proto.id}
                onClick={() => {
                  stopSpeaking();
                  setIsPlayingAudio(false);
                  setSelectedProtocolId(proto.id);
                }}
                className={`protocol-pill ${selectedProtocolId === proto.id ? "active" : ""}`}
              >
                <span className="pill-icon">{proto.icon}</span>
                <span className="pill-title">{proto.title}</span>
              </button>
            ))}
          </div>

          {/* Active Protocol Details */}
          {activeProtocol && (
            <div className="active-protocol-card">
              <div className="active-proto-header">
                <div className="active-proto-title-group">
                  <span className="active-proto-emoji">{activeProtocol.icon}</span>
                  <div>
                    <h3>{activeProtocol.title}</h3>
                    {activeProtocol.hindi_title && (
                      <span className="proto-regional-subtitle">{activeProtocol.hindi_title}</span>
                    )}
                  </div>
                </div>
                <span className="proto-urgency-badge">{activeProtocol.urgency}</span>
              </div>

              <div className="proto-summary-box">
                <p><strong>Immediate Action:</strong> {activeProtocol.summary}</p>
              </div>

              {/* Step-by-step checklist */}
              <div className="proto-steps-block">
                <h4>📋 Step-by-Step Emergency Response</h4>
                <ol className="proto-numbered-steps">
                  {activeProtocol.steps.map((step, idx) => (
                    <li key={idx}>
                      <span className="step-num-bubble">{idx + 1}</span>
                      <span className="step-text">{step}</span>
                    </li>
                  ))}
                </ol>
              </div>

              {/* Do's & Don'ts Comparison Columns */}
              <div className="dos-donts-grid">
                <div className="do-column">
                  <h5>✅ What You MUST Do</h5>
                  <ul>
                    {activeProtocol.dos.map((item, idx) => (
                      <li key={idx}>
                        <span className="check-mark">✔</span>
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="dont-column">
                  <h5>❌ What You MUST NEVER Do</h5>
                  <ul>
                    {activeProtocol.donts.map((item, idx) => (
                      <li key={idx}>
                        <span className="cross-mark">✖</span>
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          )}
        </section>

        {/* Right Column: Nearby Health Facilities & PHC Finder */}
        <section className="facilities-section">
          <div className="section-header-compact">
            <div>
              <h2>🏥 Nearby Health Facilities & PHCs</h2>
              <span className="compact-note">
                Primary Health Centres, Community Centres, and 24/7 Pharmacies
              </span>
            </div>
            <button
              onClick={handleGetLocation}
              disabled={locating}
              className="gps-location-btn"
            >
              <span className="gps-icon">📍</span>
              <span>{locating ? "Locating..." : userCoords ? "Update GPS" : "Find Near Me (GPS)"}</span>
            </button>
          </div>

          {locError && (
            <div className="loc-error-banner">
              <span>⚠️ {locError}</span>
            </div>
          )}

          {userCoords && (
            <div className="loc-success-banner">
              <span>📍 Showing facilities sorted by distance from your current coordinates.</span>
            </div>
          )}

          {/* Filter Bar */}
          <div className="facility-filters-card">
            <div className="filter-row">
              <div className="filter-input-group">
                <label>District Filter</label>
                <select
                  value={selectedDistrict}
                  onChange={handleDistrictChange}
                  className="filter-select"
                >
                  <option value="">All Districts ({districts.length})</option>
                  {districts.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>

              <div className="filter-input-group search-input">
                <label>Search Facility</label>
                <input
                  type="text"
                  placeholder="e.g. Shirur, Chandan Nagar, Jan Aushadhi..."
                  value={searchQuery}
                  onChange={handleSearchChange}
                  className="filter-text-input"
                />
              </div>
            </div>

            {/* Facility Type Quick Pills */}
            <div className="facility-type-pills">
              {[
                { type: "", label: "All Facilities" },
                { type: "PHC", label: "Primary Health Centre (PHC)" },
                { type: "CHC", label: "Community Health Centre (CHC)" },
                { type: "HOSPITAL", label: "District Hospital" },
                { type: "PHARMACY", label: "24/7 Pharmacy" },
              ].map((pill) => (
                <button
                  key={pill.type}
                  onClick={() => handleTypeChange(pill.type)}
                  className={`type-pill ${selectedType === pill.type ? "active" : ""}`}
                >
                  {pill.label}
                </button>
              ))}
            </div>
          </div>

          {/* Facilities List */}
          <div className="facility-cards-list">
            {loading ? (
              <div className="facility-loading-state">Loading facilities...</div>
            ) : facilities.length === 0 ? (
              <div className="facility-empty-state">
                <span className="empty-icon">🏥</span>
                <p>No healthcare facilities found matching the criteria.</p>
                <small>Try selecting a different district or clearing the filter.</small>
              </div>
            ) : (
              facilities.map((fac) => {
                const mapsUrl = fac.latitude && fac.longitude
                  ? `https://www.google.com/maps/dir/?api=1&destination=${fac.latitude},${fac.longitude}`
                  : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(fac.name + " " + fac.district)}`;

                return (
                  <div key={fac.id} className="facility-item-card">
                    <div className="facility-item-head">
                      <div className="fac-title-wrap">
                        <h4>{fac.name}</h4>
                        <span className={`fac-type-badge ${fac.facility_type.toLowerCase()}`}>
                          {fac.facility_type === "PHC" && "Primary Health Centre"}
                          {fac.facility_type === "CHC" && "Community Health Centre"}
                          {fac.facility_type === "HOSPITAL" && "District Hospital"}
                          {fac.facility_type === "PHARMACY" && "24/7 Pharmacy"}
                        </span>
                      </div>

                      {fac.distance_km != null && (
                        <div className="fac-distance-pill">
                          <span>📍 {fac.distance_km} km away</span>
                        </div>
                      )}
                    </div>

                    <div className="fac-address-row">
                      <span className="address-icon">🏢</span>
                      <span className="address-text">{fac.address}, {fac.district}, {fac.state} {fac.pincode ? `- ${fac.pincode}` : ""}</span>
                    </div>

                    <div className="fac-hours-row">
                      <span className="hours-badge">🕒 {fac.open_hours}</span>
                      {fac.emergency_available && (
                        <span className="emergency-avail-badge">🚨 Emergency Ready</span>
                      )}
                    </div>

                    {/* Services Tags */}
                    {fac.services_offered && fac.services_offered.length > 0 && (
                      <div className="fac-services-tags">
                        {fac.services_offered.map((srv, idx) => (
                          <span key={idx} className="service-tag">
                            {srv.includes("Venom") ? "🐍 " : srv.includes("Ambulance") ? "🚑 " : "✓ "}
                            {srv}
                          </span>
                        ))}
                      </div>
                    )}

                    {/* Action buttons */}
                    <div className="fac-card-actions">
                      <a href={`tel:${fac.phone}`} className="fac-btn call-btn">
                        <span>📞 Call {fac.phone}</span>
                      </a>
                      <a
                        href={mapsUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="fac-btn directions-btn"
                      >
                        <span>🗺️ Directions</span>
                      </a>
                      <button
                        onClick={() => handleCopyAddress(fac)}
                        className="fac-btn copy-btn"
                        title="Copy address to share"
                      >
                        <span>{copiedId === fac.id ? "✓ Copied" : "📋 Copy"}</span>
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
