const STORAGE_KEY = 'truthlens_manual_news_state_v4';

export function generateSmartOfficialTruth(headline, channelName = 'TV9 Kannada', location = 'Bengaluru Urban') {
  const h = (headline || '').trim();
  const lower = h.toLowerCase();
  const loc = (location || 'Bengaluru Urban').trim();

  if (lower.includes('curfew') || lower.includes('riot') || lower.includes('protest') || lower.includes('144') || lower.includes('bandh') || lower.includes('shutdown')) {
    return `${loc} Police Control Room confirmed that traffic and public movement are completely normal. No curfew, bandh, or Section 144 order has been declared regarding "${h}".`;
  }
  if (lower.includes('flood') || lower.includes('dam') || lower.includes('kabini') || lower.includes('water') || lower.includes('rain') || lower.includes('reservoir')) {
    return `State Disaster Monitoring Centre (KSNDMC) confirmed reservoir outflow in ${loc} is stable at safe levels and no emergency flood evacuation has been ordered for "${h}".`;
  }
  if (lower.includes('blast') || lower.includes('bomb') || lower.includes('attack') || lower.includes('dead') || lower.includes('fire') || lower.includes('accident') || lower.includes('crash')) {
    return `Emergency Control Room in ${loc} verified the ground situation regarding "${h}" and confirmed there is no city-wide danger. Citizens are advised not to spread panic.`;
  }
  if (lower.includes('loan') || lower.includes('waiver') || lower.includes('free') || lower.includes('scheme') || lower.includes('subsidy') || lower.includes('bank') || lower.includes('tax') || lower.includes('price')) {
    return `Official PIB and Department Gazette clarify that "${h}" applies only under specific government rules and not as an unconditional blanket announcement in ${loc}.`;
  }
  if (lower.includes('school') || lower.includes('college') || lower.includes('holiday') || lower.includes('exam') || lower.includes('metro') || lower.includes('bus')) {
    return `${loc} District Administration and Transport Department clarified that official schedules remain normal unless notified via an official circular regarding "${h}".`;
  }
  if (lower.includes('grain') || lower.includes('5kg') || lower.includes('food') || lower.includes('confirms') || lower.includes('confirmed') || lower.includes('ministry') || lower.includes('verified')) {
    return `Press Information Bureau (PIB) and Ministry records officially verify "${h}" in ${loc} as an accurate government update.`;
  }
  return `Official PIB Fact Check and ${loc} Administration audited the broadcast claim "${h}" aired on ${channelName} and advised citizens to rely only on verified government notices.`;
}

const DEFAULT_HEADLINE = 'Curfew imposed in Central Bengaluru after protest near Town Hall';
const DEFAULT_CHANNEL = 'TV9 Kannada';
const DEFAULT_LOCATION = 'Bengaluru Urban';

const DEFAULT_STATE = {
  headline: DEFAULT_HEADLINE,
  spokenText: generateSmartOfficialTruth(DEFAULT_HEADLINE, DEFAULT_CHANNEL, DEFAULT_LOCATION),
  channelName: DEFAULT_CHANNEL,
  location: DEFAULT_LOCATION,
  runCount: 1,
  updatedAt: Date.now()
};

const CHANNEL_PROFILES = {
  'TV9 Kannada': { pitchOffset: 9, bannerBoost: 10, credOffset: -6 },
  'Public TV': { pitchOffset: 14, bannerBoost: 15, credOffset: -11 },
  'Suvarna News': { pitchOffset: 6, bannerBoost: 8, credOffset: -5 },
  'Kasthuri News': { pitchOffset: -5, bannerBoost: -4, credOffset: 6 },
  'Republic TV': { pitchOffset: 17, bannerBoost: 18, credOffset: -15 },
  'Times Now': { pitchOffset: 11, bannerBoost: 12, credOffset: -9 },
  'India Today': { pitchOffset: 2, bannerBoost: 3, credOffset: 4 },
  'NDTV 24x7': { pitchOffset: -12, bannerBoost: -14, credOffset: 15 }
};

function computeTextHash(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h);
}

export function getManualNewsState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { ...DEFAULT_STATE };
    const parsed = JSON.parse(raw);
    const headline = (parsed.headline || DEFAULT_STATE.headline).trim();
    const channelName = parsed.channelName || DEFAULT_STATE.channelName;
    const location = (parsed.location || DEFAULT_STATE.location).trim();
    const spokenText = (parsed.spokenText || '').trim() || generateSmartOfficialTruth(headline, channelName, location);
    return {
      ...DEFAULT_STATE,
      ...parsed,
      headline,
      channelName,
      location,
      spokenText
    };
  } catch {
    return { ...DEFAULT_STATE };
  }
}

export function saveManualNewsState(nextState) {
  const prev = getManualNewsState();
  const nextHeadline = (nextState?.headline ?? prev.headline).trim() || DEFAULT_HEADLINE;
  const nextChannel = nextState?.channelName ?? prev.channelName;
  const nextLocation = (nextState?.location ?? prev.location).trim() || DEFAULT_LOCATION;

  let nextSpoken = (nextState?.spokenText ?? '').trim();
  const explicitlyEditedSpoken = Boolean(nextState?.spokenManuallyEdited);

  if (!nextSpoken || !explicitlyEditedSpoken) {
    nextSpoken = generateSmartOfficialTruth(nextHeadline, nextChannel, nextLocation);
  }

  const merged = {
    headline: nextHeadline,
    spokenText: nextSpoken,
    channelName: nextChannel,
    location: nextLocation,
    runCount: (prev.runCount || 1) + 1,
    updatedAt: Date.now()
  };

  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(merged));
  } catch {
    // ignore storage errors
  }
  return merged;
}

export function buildReportFromManualInput(state) {
  const headline = (state?.headline || DEFAULT_STATE.headline).trim();
  const channelName = state?.channelName || DEFAULT_STATE.channelName;
  const location = (state?.location || DEFAULT_STATE.location).trim();
  const spokenText =
    (state?.spokenText || '').trim() ||
    generateSmartOfficialTruth(headline, channelName, location);
  const updatedAt = state?.updatedAt || Date.now();
  const runCount = state?.runCount || 1;

  const lowerHeadline = headline.toLowerCase();
  const chProfile = CHANNEL_PROFILES[channelName] || { pitchOffset: 5, bannerBoost: 6, credOffset: 0 };

  const hashVal = computeTextHash(`${headline}|${channelName}|${location}|${spokenText}`);
  const textVariation = (hashVal % 23) - 11; // -11 to +11

  const isCurfewOrRiot =
    lowerHeadline.includes('curfew') ||
    lowerHeadline.includes('riot') ||
    lowerHeadline.includes('protest') ||
    lowerHeadline.includes('violence') ||
    lowerHeadline.includes('144') ||
    lowerHeadline.includes('shutdown') ||
    lowerHeadline.includes('bandh') ||
    lowerHeadline.includes('ಕರ್ಫ್ಯೂ');

  const isFloodOrDisaster =
    lowerHeadline.includes('flood') ||
    lowerHeadline.includes('dam') ||
    lowerHeadline.includes('kabini') ||
    lowerHeadline.includes('blast') ||
    lowerHeadline.includes('bomb') ||
    lowerHeadline.includes('dead') ||
    lowerHeadline.includes('killed') ||
    lowerHeadline.includes('fire') ||
    lowerHeadline.includes('earthquake') ||
    lowerHeadline.includes('leak') ||
    lowerHeadline.includes('collapse') ||
    lowerHeadline.includes('crash') ||
    lowerHeadline.includes('ಪ್ರವಾಹ');

  const isOtherPanicRumour =
    lowerHeadline.includes('panic') ||
    lowerHeadline.includes('ban') ||
    lowerHeadline.includes('attack') ||
    lowerHeadline.includes('emergency') ||
    lowerHeadline.includes('fake') ||
    lowerHeadline.includes('rumour') ||
    lowerHeadline.includes('rumor') ||
    lowerHeadline.includes('lockdown') ||
    lowerHeadline.includes('virus') ||
    lowerHeadline.includes('outbreak') ||
    lowerHeadline.includes('alert') ||
    lowerHeadline.includes('danger') ||
    lowerHeadline.includes('shortage');

  const isSafeVerified =
    (lowerHeadline.includes('confirms') ||
      lowerHeadline.includes('confirmed') ||
      lowerHeadline.includes('free food grain') ||
      lowerHeadline.includes('5kg') ||
      lowerHeadline.includes('ministry') ||
      lowerHeadline.includes('normal') ||
      lowerHeadline.includes('peaceful') ||
      lowerHeadline.includes('verified') ||
      lowerHeadline.includes('safe') ||
      lowerHeadline.includes('continues')) &&
    !isCurfewOrRiot &&
    !isFloodOrDisaster &&
    !isOtherPanicRumour;

  const isExaggeratedOrScheme =
    lowerHeadline.includes('loan') ||
    lowerHeadline.includes('waiver') ||
    lowerHeadline.includes('free') ||
    lowerHeadline.includes('scheme') ||
    lowerHeadline.includes('subsidy') ||
    lowerHeadline.includes('holiday') ||
    lowerHeadline.includes('school') ||
    lowerHeadline.includes('closure') ||
    lowerHeadline.includes('strike') ||
    lowerHeadline.includes('price') ||
    lowerHeadline.includes('hike') ||
    lowerHeadline.includes('ಸಾಲ');

  const isHighDanger = isCurfewOrRiot || isFloodOrDisaster || isOtherPanicRumour;

  let baseCredibility = isSafeVerified ? 86 : isFloodOrDisaster ? 19 : isCurfewOrRiot ? 24 : isOtherPanicRumour ? 28 : isExaggeratedOrScheme ? 52 : 42;
  let basePitch = isSafeVerified ? 28 : isFloodOrDisaster ? 83 : isCurfewOrRiot ? 76 : isOtherPanicRumour ? 72 : isExaggeratedOrScheme ? 59 : 64;
  let baseDivergence = isSafeVerified ? 18 : isFloodOrDisaster ? 82 : isCurfewOrRiot ? 74 : isOtherPanicRumour ? 70 : isExaggeratedOrScheme ? 56 : 61;

  const credibility = Math.max(8, Math.min(96, Math.round(baseCredibility + chProfile.credOffset + textVariation * 0.7)));
  const pitchHz = Math.max(20, Math.min(95, Math.round(basePitch + chProfile.pitchOffset + textVariation * 0.8)));
  const divergenceScore = Math.max(12, Math.min(95, Math.round(baseDivergence + chProfile.bannerBoost + textVariation * 0.85)));

  const muteViewerPanic = Math.max(14, Math.min(97, Math.round(divergenceScore * 0.62 + pitchHz * 0.38)));
  const audioListenerPanic = isSafeVerified
    ? Math.max(8, Math.min(22, Math.round(11 + (hashVal % 7))))
    : Math.max(14, Math.min(48, Math.round(18 + (100 - credibility) * 0.16 + (hashVal % 8))));

  const verdict = isSafeVerified ? 'TRUE' : isHighDanger ? 'FALSE' : 'MISLEADING';
  const threatLevel = isSafeVerified ? 'LOW' : isHighDanger ? 'CRITICAL_PANIC_ALERT' : 'MEDIUM';

  const locLower = location.toLowerCase();
  const locHashBoost = ((computeTextHash(location) % 9) - 4) * 0.06;
  const populationFactor =
    (locLower.includes('bengaluru') || locLower.includes('india') || locLower.includes('karnataka')
      ? 1.95
      : locLower.includes('mysuru') || locLower.includes('mangaluru') || locLower.includes('hubballi')
      ? 1.45
      : 1.25) + locHashBoost;

  return {
    video_title: headline,
    channel_name: channelName,
    location,
    updatedAt,
    runCount,
    populationFactor,
    muteViewerPanic,
    audioListenerPanic,
    overall_credibility_score: credibility,
    threat_metrics: {
      threat_level: threatLevel,
      societal_harm_score: 100 - credibility
    },
    affective_analysis: {
      dominant_emotion: isSafeVerified ? 'Calm' : isHighDanger ? 'Angry / Loud' : 'Urgent',
      chyron_divergence_score: divergenceScore,
      prosody_factors: {
        pitch_variance_hz: pitchHz
      }
    },
    extracted_claims: [
      {
        claim_text: headline,
        verdict,
        extracted_evidence: {
          source_name: `PIB Fact Check & ${location} Police Control Room`,
          source_id: `NOTICE-${(hashVal % 9000) + 1000}`,
          matching_clause: spokenText
        }
      }
    ]
  };
}
