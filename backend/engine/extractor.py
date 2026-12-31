"""Extract crossword candidates (answer, clues, topic, source) from news articles.

Each candidate supports three clue tiers controlled by the creator's learned
clue_difficulty[topic] parameter:
  - easy   (accessible): clue closely mirrors the headline with a masked blank
                         and a brief context hint (solvable from headline only).
  - medium (balanced):   clue uses the article summary/context with the answer
                         masked, plus topic/role framing.
  - hard   (challenging): clue leans on deeper body-text detail or indirect
                          definition, making headline-only solving noticeably harder.

Also tracks `in_headline`: True if the answer appears directly in the headline,
False if it comes only from the article summary/body (which creates a natural,
realistic information asymmetry between on-topic and off-topic personas).
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

WORD_RE = re.compile(r"\b[A-Za-z]{4,9}\b")
ALPHA_RE = re.compile(r"[^a-z]")

# Common English stopwords / filler / news-wire words we never want as crossword answers
STOPWORDS: Set[str] = {
    "the", "and", "for", "with", "from", "that", "this", "have", "will", "into",
    "over", "after", "about", "what", "when", "where", "which", "while", "more",
    "most", "some", "such", "than", "then", "them", "they", "their", "there",
    "were", "been", "being", "also", "back", "best", "both", "came", "come",
    "could", "does", "done", "down", "each", "even", "ever", "find", "first",
    "four", "five", "from", "full", "gave", "give", "goes", "going", "good",
    "have", "here", "high", "home", "just", "keep", "know", "last", "late",
    "left", "less", "life", "like", "live", "long", "look", "made", "make",
    "many", "may", "mean", "much", "must", "name", "near", "need", "news",
    "next", "nine", "none", "once", "only", "open", "other", "ours", "part",
    "past", "play", "read", "real", "said", "same", "says", "seen", "self",
    "send", "sent", "seven", "shall", "show", "side", "since", "soon", "such",
    "sure", "take", "tell", "than", "them", "these", "thing", "think", "third",
    "this", "those", "three", "time", "told", "took", "turn", "under", "until",
    "upon", "used", "very", "want", "week", "well", "went", "were", "what",
    "when", "while", "whom", "whose", "wide", "will", "with", "word", "work",
    "would", "year", "years", "your", "yourself", "before", "behind", "below",
    "between", "beyond", "cannot", "called", "change", "during", "either",
    "enough", "every", "follow", "former", "found", "friend", "further",
    "getting", "given", "gives", "great", "having", "inside", "itself",
    "known", "large", "later", "least", "likely", "little", "looks", "makes",
    "making", "might", "month", "months", "never", "night", "nothing", "number",
    "often", "others", "people", "person", "place", "point", "rather", "really",
    "reason", "report", "reports", "review", "right", "saying", "second",
    "should", "should", "since", "small", "something", "sometimes", "still",
    "story", "strong", "things", "though", "thought", "through", "today",
    "together", "toward", "towards", "trying", "using", "various", "without",
    "words", "world", "wrong", "young", "could", "bbc", "guardian", "reuters",
    "npr", "watch", "listen", "video", "audio", "podcast", "photo", "photos",
    "images", "image", "pictures", "picture", "update", "updates", "breaking",
    "morning", "evening", "weekend", "monday", "tuesday", "wednesday",
    "thursday", "friday", "saturday", "sunday", "january", "february",
    "march", "april", "june", "july", "august", "september", "october",
    "november", "december", "christmas", "boxing", "year", "days", "week",
    "hours", "hour", "half", "again", "always", "among", "another", "around",
    "because", "become", "becomes", "became", "before", "began", "begin",
    "brings", "brought", "build", "built", "comes", "coming", "continue",
    "reading", "earlier", "early", "end", "even", "every", "extra", "facing",
    "faces", "faced", "feels", "felt", "final", "finds", "following", "gets",
    "gives", "going", "gone", "goodbye", "great", "group", "happens", "heard",
    "helps", "holds", "hopes", "house", "however", "includes", "including",
    "instead", "keeps", "knows", "latest", "leads", "leave", "leaving", "lives",
    "looking", "loses", "losing", "major", "means", "meant", "might", "moves",
    "moving", "named", "needs", "newer", "newly", "noted", "notes", "offers",
    "older", "opens", "plans", "played", "plays", "playing", "points", "posts",
    "puts", "putting", "quite", "ready", "recent", "return", "returns", "rise",
    "rises", "rising", "runs", "running", "says", "seems", "seemed", "seems",
    "sends", "series", "sets", "setting", "seven", "share", "shared", "shares",
    "shows", "shown", "signs", "since", "soon", "sorry", "speak", "speaks",
    "spend", "spent", "start", "starts", "started", "stays", "stop", "stops",
    "takes", "taken", "taking", "talks", "talked", "tells", "thank", "thanks",
    "their", "there", "these", "thing", "think", "thinks", "three", "times",
    "today", "topic", "total", "tried", "tries", "turns", "turned", "twelve",
    "twenty", "twice", "types", "under", "wants", "wanted", "weeks", "where",
    "which", "whole", "whose", "within", "woman", "women", "works", "worked",
    "wrote", "years", "young", "ahead", "almost", "along", "already", "always",
    "asked", "backs", "being", "better", "bigger", "black", "brief", "brown",
    "carry", "cases", "cause", "check", "clear", "close", "dated", "dealt",
    "doing", "drawn", "driven", "drops", "ended", "enters", "every", "falls",
    "fewer", "filled", "focus", "force", "forms", "front", "fully", "given",
    "given", "gives", "green", "grown", "hands", "heads", "heavy", "helps",
    "ideas", "issue", "issues", "joint", "known", "knows", "large", "learn",
    "level", "light", "lines", "local", "lower", "marked", "marks", "maybe",
    "means", "meets", "money", "named", "names", "needs", "noted", "offer",
    "often", "order", "parts", "parts", "piece", "places", "press", "prove",
    "quick", "quiet", "quite", "raise", "raises", "raised", "reach", "ready",
    "saved", "saves", "scale", "scene", "seems", "sense", "serve", "shaped",
    "short", "shown", "sides", "simple", "single", "since", "sites", "solid",
    "sound", "space", "special", "spoke", "staff", "stand", "state", "steps",
    "stock", "stood", "store", "study", "style", "taken", "talks", "terms",
    "their", "third", "three", "throw", "times", "title", "today", "touch",
    "track", "trade", "trial", "tried", "tries", "turns", "twice", "union",
    "units", "upper", "urban", "usual", "value", "views", "visit", "voice",
    "voted", "votes", "waiting", "wants", "watch", "water", "while", "white",
    "whole", "whose", "wider", "without", "words", "would", "write", "written",
    "wrong", "wrote", "yours", "based", "built", "check", "claim", "claims",
    "clear", "close", "comes", "could", "cover", "cross", "daily", "deals",
    "debate", "detail", "didnt", "doesnt", "doing", "doubt", "dozen", "drive",
    "empty", "ended", "enter", "equal", "event", "exact", "exist", "extra",
    "faces", "facts", "fails", "false", "favor", "feeds", "feels", "field",
    "fight", "finds", "fixed", "forms", "found", "frame", "fresh", "front",
    "fully", "funny", "given", "glass", "goals", "going", "green", "ground",
    "guide", "happy", "heard", "heart", "heavy", "holds", "hoped", "hopes",
    "hours", "human", "image", "index", "inner", "issue", "joint", "judged",
    "keeps", "kills", "kinds", "known", "label", "later", "laugh", "leads",
    "learn", "leave", "legal", "level", "light", "limit", "links", "lists",
    "lived", "lives", "loads", "local", "looks", "loose", "loved", "loves",
    "lower", "lucky", "major", "makes", "marks", "match", "maybe", "meant",
    "meets", "miles", "minor", "mixed", "model", "modes", "moved", "moves",
    "names", "needs", "noted", "notes", "novel", "offer", "older", "opens",
    "other", "ought", "outer", "owned", "owner", "pages", "panel", "paper",
    "parts", "party", "pause", "piece", "place", "plain", "plans", "plant",
    "plate", "plays", "plots", "point", "posed", "posts", "power", "press",
    "price", "pride", "prime", "prior", "proof", "proud", "prove", "quick",
    "quiet", "quite", "quote", "raises", "range", "rapid", "rated", "rates",
    "reach", "reads", "ready", "refer", "reply", "reset", "right", "rings",
    "rises", "risks", "rooms", "rough", "round", "route", "royal", "rules",
    "sales", "saved", "saves", "scale", "scene", "scope", "score", "seats",
    "seems", "sells", "sense", "serve", "seven", "shall", "shape", "share",
    "sharp", "sheet", "shift", "shock", "shoot", "short", "shown", "shows",
    "sides", "sight", "signs", "since", "sixth", "sizes", "skill", "sleep",
    "slice", "slide", "small", "smart", "smile", "smoke", "solid", "solve",
    "sorry", "sorts", "sound", "south", "speak", "speed", "spend", "spent",
    "split", "spoke", "spots", "staff", "stage", "stand", "stars", "start",
    "state", "stays", "steam", "steel", "steps", "stick", "still", "stock",
    "stone", "stood", "stops", "store", "storm", "story", "strip", "stuck",
    "study", "stuff", "style", "sugar", "suite", "super", "sweet", "table",
    "takes", "talks", "tapes", "tasks", "taste", "taxes", "teach", "teams",
    "tells", "tends", "terms", "tests", "thank", "theft", "theme", "thick",
    "thing", "think", "third", "those", "three", "throw", "tight", "times",
    "tired", "title", "today", "topic", "total", "touch", "tough", "tower",
    "track", "trade", "train", "treat", "trend", "trial", "tried", "tries",
    "truly", "trust", "truth", "turns", "twice", "types", "ultra", "unclear",
    "union", "units", "upper", "upset", "urban", "usage", "usual", "valid",
    "value", "video", "views", "visit", "vital", "voice", "votes", "wages",
    "waist", "walks", "walls", "wants", "waste", "watch", "water", "waves",
    "weeks", "weigh", "weird", "wells", "whose", "wider", "width", "wired",
    "wives", "woman", "women", "woods", "words", "works", "world", "worry",
    "worse", "worst", "worth", "would", "wound", "write", "wrong", "wrote",
    "yards", "years", "yield", "young", "youth", "zones", "about", "above",
    "across", "actual", "added", "after", "again", "agree", "ahead", "aimed",
    "allows", "almost", "alone", "along", "already", "always", "among",
    "amount", "animal", "annual", "answer", "anyone", "appear", "apply",
    "areas", "around", "arrive", "asked", "assume", "attend", "avoid",
    "aware", "awful", "based", "basic", "becomes", "before", "began", "begin",
    "behind", "belief", "below", "beside", "better", "beyond", "bigger",
    "billion", "blocks", "boards", "books", "border", "bottom", "branch",
    "bright", "brings", "broad", "broken", "budget", "builds", "buyers",
    "called", "calls", "camera", "canada", "cannot", "career", "carried",
    "causes", "center", "centre", "chance", "change", "charge", "choice",
    "choose", "chosen", "cities", "claims", "closer", "closer", "coming",
    "common", "comply", "create", "credit", "damage", "danger", "dealing",
    "decide", "deeply", "degree", "demand", "design", "detail", "differ",
    "dinner", "direct", "doctor", "dollar", "double", "driven", "driver",
    "during", "easier", "easily", "effect", "effort", "either", "eleven",
    "enable", "energy", "engage", "engine", "enough", "ensure", "entire",
    "entity", "equity", "escape", "estate", "events", "except", "expand",
    "expect", "expert", "export", "extend", "extent", "factor", "failed",
    "fairly", "family", "famous", "faster", "father", "faulty", "favour",
    "fellow", "female", "fields", "figure", "filled", "filter", "finger",
    "finish", "firmly", "fiscal", "flight", "follow", "forced", "forces",
    "forest", "forget", "format", "formed", "former", "fourth", "freeze",
    "friend", "future", "gained", "garden", "gather", "gender", "gentle",
    "giving", "global", "golden", "ground", "groups", "growth", "guilty",
    "handle", "happen", "hardly", "headed", "health", "height", "helped",
    "hidden", "higher", "highly", "holder", "honest", "hoped", "horror",
    "horses", "hosted", "hotels", "houses", "ignore", "impact", "import",
    "impose", "indeed", "inform", "injury", "inside", "intend", "invest",
    "invite", "island", "itself", "joined", "killed", "killer", "kindle",
    "kitchen", "lacking", "ladder", "lately", "launch", "layers", "leader",
    "league", "leaves", "length", "lesson", "letter", "levels", "likely",
    "limits", "linked", "listen", "little", "living", "loaded", "longer",
    "looked", "losing", "losses", "lovely", "lowest", "mainly", "making",
    "manage", "manner", "margin", "marked", "market", "master", "matter",
    "medium", "member", "memory", "mental", "merely", "method", "middle",
    "minute", "missed", "mobile", "modern", "modest", "moment", "mother",
    "motion", "moving", "murder", "mutual", "myself", "narrow", "nation",
    "native", "nature", "nearby", "nearly", "needed", "neither", "nights",
    "nobody", "normal", "notice", "notion", "number", "object", "obtain",
    "office", "offset", "oldest", "online", "opened", "option", "orange",
    "orders", "origin", "others", "output", "packed", "palace", "parent",
    "partly", "passed", "pastor", "patent", "period", "permit", "person",
    "phases", "phones", "picked", "pieces", "placed", "places", "planet",
    "plants", "played", "player", "please", "plenty", "pocket", "points",
    "police", "policy", "polish", "poorly", "postal", "posted", "pounds",
    "powers", "prefer", "pretty", "prices", "priest", "prince", "prints",
    "prison", "profit", "proper", "proved", "proven", "public", "pulled",
    "purely", "purple", "pushed", "puzzle", "racial", "raised", "raises",
    "random", "rarely", "rather", "rating", "reader", "really", "reason",
    "recall", "recent", "record", "reduce", "reform", "refuse", "regard",
    "region", "relate", "relief", "remain", "remark", "remind", "remote",
    "remove", "repair", "repeat", "report", "rescue", "resist", "resort",
    "result", "retail", "retain", "retire", "return", "reveal", "review",
    "revive", "reward", "riding", "rising", "robust", "rolled", "rounds",
    "routes", "ruling", "runner", "rushed", "safety", "salary", "sample",
    "saving", "saying", "scheme", "school", "screen", "search", "season",
    "second", "secret", "sector", "secure", "seeing", "seemed", "select",
    "senior", "series", "served", "server", "settle", "severe", "shadow",
    "shaped", "shared", "sheets", "shield", "shifts", "shines", "shirts",
    "should", "showed", "shower", "signal", "signed", "silent", "silver",
    "simple", "simply", "single", "sister", "slight", "slowly", "smooth",
    "social", "solely", "sought", "source", "speech", "sphere", "spoken",
    "spread", "spring", "square", "stable", "staged", "stands", "stated",
    "states", "status", "stayed", "steady", "stolen", "stores", "strain",
    "stream", "street", "stress", "strict", "strike", "string", "stroke",
    "strong", "struck", "studio", "submit", "subtle", "sudden", "suffer",
    "suited", "summer", "sunday", "sunset", "supply", "surely", "survey",
    "switch", "symbol", "system", "tables", "taking", "talent", "talked",
    "target", "taught", "tennis", "terror", "thanks", "theory", "things",
    "thirty", "though", "threat", "thrown", "ticket", "timing", "tissue",
    "titled", "toward", "tracks", "traded", "trails", "trains", "treaty",
    "trends", "trials", "tribal", "tricks", "triple", "troops", "trying",
    "tunnel", "turned", "twelve", "twenty", "unable", "unique", "united",
    "unless", "unlike", "update", "useful", "valley", "values", "varied",
    "varies", "vastly", "vendor", "verbal", "verify", "versus", "vessel",
    "victim", "videos", "viewer", "virtue", "vision", "visits", "visual",
    "voices", "volume", "voters", "voting", "waited", "walked", "walled",
    "wanted", "warmly", "warned", "wasn", "wealth", "weapon", "weekly",
    "weight", "whilst", "widely", "willow", "window", "winner", "winter",
    "wisdom", "wished", "within", "wonder", "wooden", "worked", "worker",
    "worlds", "worthy", "yellow", "yonder", "younger", "yourself",
    "million", "billion", "percent", "percent", "hundred", "thousand",
    "article", "podcast", "comment", "edition", "england", "british",
    "america", "country", "players", "winning", "against", "between",
    "through", "without", "another", "because", "nothing", "several",
    "general", "certain", "special", "central", "current", "already",
    "weekend", "evening", "morning", "weather", "outside", "however",
    "whether", "history", "believe", "support", "suggest", "contain",
    "explain", "present", "produce", "develop", "consider", "continue",
    "remember", "interest", "decision", "question", "national", "personal",
    "business", "company", "services", "together", "industry", "starting",
    "official", "original", "previous", "actually", "recently", "probably",
    "suddenly", "directly", "possible", "everyone", "anything", "someone",
    "everything", "whatever", "whenever", "wherever", "although", "announce",
    "announced", "reveals", "revealed", "reported", "according", "including",
    "director", "manager", "champion", "festival", "concert", "episode",
}

# Remove domain-rich nouns we actually DO want as great crossword answers!
STOPWORDS -= {
    "budget", "treaty", "tunnel", "island", "palace", "prison", "market",
    "ticket", "tennis", "league", "season", "strike", "rocket", "planet",
    "galaxy", "cinema", "studio", "screen", "silver", "golden", "winter",
    "summer", "spring", "autumn", "forest", "valley", "desert", "border",
    "bridge", "castle", "church", "temple", "museum", "school", "campus",
    "police", "safety", "energy", "salary", "credit", "profit", "supply",
    "demand", "export", "import", "merger", "tariffs", "census", "ballot",
    "senate", "summit", "reform", "rescue", "vessel", "flight", "harbor",
    "harbour", "target", "trophy", "medals", "finals", "record", "runner",
    "striker", "keeper", "captain", "bowler", "wicket", "inning", "umpire",
    "derby", "penalty", "tackle", "sprint", "relay", "boxing", "rugby",
    "cricket", "soccer", "hockey", "series", "opener", "debut", "comeback",
    "album", "single", "singer", "guitar", "comedy", "drama", "thriller",
    "trailer", "sequel", "remake", "oscar", "oscars", "bafta", "grammy",
    "chorus", "lyrics", "melody", "concert", "encore", "opera", "ballet",
    "novel", "author", "memoir", "poems", "poetry", "artist", "canvas",
    "actor", "actress", "cast", "script", "scenes", "stage", "theater",
    "theatre", "venue", "biopic", "ballad", "vinyl", "charts", "fame",
    "hacker", "cipher", "server", "router", "laptop", "mobile", "camera",
    "sensor", "patent", "silicon", "robots", "drone", "drones", "crypto",
    "wallet", "cloud", "model", "models", "chips", "power", "solar",
    "carbon", "diesel", "petrol", "fusion", "nuclear", "climate", "flood",
    "storm", "quakes", "drought", "wildfire", "tariff", "inflation", "bonds",
    "dollar", "pound", "rupee", "banks", "lender", "equity", "shares",
    "stocks", "index", "rally", "slump", "rebound", "growth", "deficit",
    "surplus", "debt", "audit", "fraud", "fines", "lawsuit", "court",
    "judge", "jury", "trial", "verdict", "appeal", "bail", "treaty",
    "border", "visa", "asylum", "envoy", "talks", "truce", "ceasefire",
    "sanction", "fleet", "missile", "radar", "tank", "navy", "army",
    "virus", "vaccine", "cancer", "clinic", "doctor", "nurse", "heart",
    "brain", "sleep", "fever", "stroke", "gene", "genes", "fossil",
    "orbit", "lunar", "mars", "comet", "rover", "launch", "space",
    "stars", "cosmos", "probe", "signal", "mirror", "laser", "glass",
    "steel", "copper", "nickel", "cobalt", "cotton", "wheat", "coffee",
    "sugar", "cocoa", "butter", "cheese", "bread", "pasta", "curry",
    "medal", "title", "coach", "squad", "pitch", "goals", "score",
    "match", "round", "group", "draw", "tour", "test", "ashes",
    "player", "winner", "loser", "champ", "crown", "award", "prize",
    "music", "movie", "films", "songs", "bands", "track", "sound",
    "voice", "dance", "books", "story", "tales", "magic", "ghost",
    "crime", "heist", "spy", "royal", "queen", "king", "prince",
    "mayor", "voter", "votes", "seats", "bills", "taxes", "rates",
    "trade", "price", "costs", "sales", "deals", "buyer", "owner",
    "tower", "river", "ocean", "beach", "coast", "north", "south",
}

TOPIC_DOMAIN_WORDS: Dict[str, Set[str]] = {
    "sports": {
        "wicket", "bowler", "striker", "keeper", "umpire", "inning", "innings",
        "trophy", "medal", "medals", "league", "derby", "ashes", "penalty",
        "tackle", "sprint", "relay", "rugby", "cricket", "soccer", "hockey",
        "tennis", "finals", "title", "coach", "squad", "pitch", "goals",
        "score", "match", "opener", "debut", "runner", "captain", "player",
        "winner", "champ", "crown", "tour", "test", "serve", "volley", "putt",
        "driver", "circuit", "podium", "lap", "laps", "try", "tries", "scrum",
        "goal", "cup", "club", "team", "fans", "draw", "win", "wins", "lost",
        "boxing", "fighter", "bout", "ring", "gloves", "racing", "horse",
        "jockey", "stump", "stumps", "crease", "over", "overs", "batsman",
        "batter", "yorker", "bouncer", "caught", "lbw", "dribble", "header",
        "corner", "assist", "clean", "sheet", "treble", "points", "table",
        "season", "fixtures", "stadium", "arena", "olympic", "world", "record",
        "halftime", "kickoff", "referee", "var", "offside", "redcard", "playoff",
        "bowls", "golf", "birdie", "bogey", "eagle", "green", "fairway", "bunker",
        "wrestling", "swimming", "cycling", "peloton", "velodrome", "marathons",
    },
    "entertainment": {
        "album", "single", "singer", "guitar", "comedy", "drama", "thriller",
        "trailer", "sequel", "remake", "oscar", "oscars", "bafta", "grammy",
        "chorus", "lyrics", "melody", "concert", "encore", "opera", "ballet",
        "novel", "author", "memoir", "poetry", "artist", "canvas", "actor",
        "actress", "script", "scenes", "stage", "theater", "theatre", "venue",
        "biopic", "ballad", "vinyl", "charts", "music", "movie", "films",
        "songs", "bands", "track", "sound", "voice", "dance", "books", "story",
        "cinema", "studio", "screen", "series", "season", "episode", "show",
        "star", "stars", "fame", "award", "awards", "prize", "pop", "rock",
        "jazz", "indie", "rap", "hiphop", "tour", "gig", "gigs", "fan",
        "debut", "cast", "plot", "role", "roles", "director", "comedy",
        "horror", "scifi", "anime", "comic", "comics", "museum", "gallery",
        "poet", "verse", "stanza", "chord", "tempo", "drums", "piano", "bass",
        "violin", "brass", "choir", "trio", "duet", "solo", "live", "fest",
        "review", "critic", "rating", "box", "office", "streaming", "netflix",
        "disney", "hbo", "soundtrack", "premiere", "festival", "cannes",
    },
    "current_affairs": {
        "budget", "treaty", "tariff", "tariffs", "merger", "census", "ballot",
        "senate", "summit", "reform", "rescue", "police", "court", "judge",
        "jury", "trial", "verdict", "appeal", "border", "visa", "asylum",
        "envoy", "truce", "sanction", "missile", "radar", "navy", "army",
        "virus", "vaccine", "cancer", "clinic", "doctor", "nurse", "solar",
        "carbon", "diesel", "petrol", "fusion", "nuclear", "climate", "flood",
        "storm", "drought", "market", "growth", "deficit", "surplus", "debt",
        "audit", "fraud", "fines", "lawsuit", "dollar", "pound", "rupee",
        "banks", "lender", "equity", "shares", "stocks", "index", "rally",
        "slump", "hacker", "cipher", "server", "router", "laptop", "mobile",
        "sensor", "patent", "silicon", "robots", "drone", "drones", "crypto",
        "cloud", "chips", "energy", "power", "orbit", "lunar", "mars", "comet",
        "rover", "launch", "space", "laser", "steel", "copper", "nickel",
        "mayor", "voter", "votes", "seats", "bills", "taxes", "rates", "trade",
        "price", "costs", "sales", "deals", "buyer", "owner", "policy", "state",
        "china", "india", "europe", "russia", "ukraine", "france", "german",
        "labour", "tory", "green", "leader", "minister", "cabinet", "strike",
        "union", "wages", "jobs", "hiring", "layoff", "housing", "rent", "rail",
        "flight", "vessel", "port", "cable", "grid", "ai", "data", "privacy",
    },
}


def _contains_answer(clue: str, answer: str) -> bool:
    """Exact match for check_puzzle.py's anti-spoiler check."""
    return answer.lower() in ALPHA_RE.sub("", clue.lower())


def _mask_word(text: str, word: str) -> str:
    """Replace occurrences of word (and simple plural/possessive) with blanks."""
    pattern = re.compile(rf"\b{re.escape(word)}(?:s|es|ed|ing|'s)?\b", re.I)
    return pattern.sub("_____", text)


def _first_sentence(text: str, max_len: int = 135) -> str:
    if not text:
        return ""
    # Split on sentence boundaries
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    s = parts[0] if parts else text.strip()
    if len(s) > max_len:
        s = s[:max_len].rsplit(" ", 1)[0] + "..."
    return s


def _sentence_containing(text: str, word: str, max_len: int = 140) -> Optional[str]:
    if not text:
        return None
    for s in re.split(r"(?<=[.!?])\s+", text.strip()):
        if re.search(rf"\b{re.escape(word)}\b", s, re.I):
            if len(s) > max_len:
                # Center window around match
                m = re.search(rf"\b{re.escape(word)}\b", s, re.I)
                if m:
                    start = max(0, m.start() - 55)
                    end = min(len(s), m.end() + 65)
                    s = ("..." if start > 0 else "") + s[start:end].strip() + ("..." if end < len(s) else "")
            return s.strip()
    return None


def _score_word(word: str, topic: str, in_headline: bool, is_proper: bool) -> float:
    wl = word.lower()
    score = 0.0
    if 5 <= len(word) <= 7:
        score += 2.2
    elif len(word) in (4, 8):
        score += 1.4
    else:
        score += 0.6

    if wl in TOPIC_DOMAIN_WORDS.get(topic, set()):
        score += 3.0
    if in_headline:
        score += 0.9
    if is_proper:
        score += 1.1

    # Prefer words with decent vowel count & common crossing letters
    vowels = sum(1 for c in wl if c in "aeiou")
    if 1 <= vowels <= len(wl) // 2 + 1:
        score += 0.8
    common_cross = sum(1 for c in wl if c in "eariotnslcudpm")
    score += 0.12 * common_cross
    return score


def _make_clue_tiers(
    word: str,
    topic: str,
    title: str,
    summary: str,
    in_headline: bool,
) -> Dict[str, str]:
    """Generate easy, medium, and hard clue variants for a candidate word."""
    topic_label = {
        "sports": "Sports",
        "entertainment": "Arts & entertainment",
        "current_affairs": "News",
    }.get(topic, "News")

    # Easy clue: headline with masked word + clear framing
    if in_headline:
        easy = _mask_word(title, word)
        if _contains_answer(easy, word):
            easy = f"{topic_label} headline blank ({len(word)} letters)"
    else:
        sent = _sentence_containing(summary, word) or _first_sentence(summary)
        easy = _mask_word(sent, word) if sent else f"{topic_label} report term ({len(word)} letters)"

    # Medium clue: summary context if available, else slightly trimmed headline
    med_src = _sentence_containing(summary, word)
    if med_src and len(med_src) >= 25:
        medium = _mask_word(med_src, word)
    else:
        # Trim the prefix before colon/dash if present
        base = title.split(" - ")[0].split(": ", 1)[-1]
        medium = _mask_word(base, word)
        if len(medium) < 18:
            medium = f"{topic_label}: {_mask_word(title, word)}"

    # Hard clue: indirect framing using secondary clause / summary without full headline giveaway
    alt_src = _sentence_containing(summary, word, max_len=115)
    if alt_src:
        # Strip leading phrases and replace with a concise news-clue style
        hard = _mask_word(alt_src, word)
        # Remove obvious topic giveaway words and trim if long
        hard_words = hard.split()
        if len(hard_words) > 14:
            # Keep compact window centered on the blank
            idx = next((i for i, w in enumerate(hard_words) if "_____" in w), len(hard_words) // 2)
            lo = max(0, idx - 5)
            hi = min(len(hard_words), idx + 6)
            hard = " ".join(hard_words[lo:hi])
            if lo > 0:
                hard = "..." + hard
            if hi < len(hard_words):
                hard = hard + "..."
    else:
        hard = f"{topic_label} brief ({len(word)}): {_mask_word(title, word).split(':')[0][:75]}"

    # Final safety pass: never leak the answer inside any clue tier
    for key, val in [("easy", easy), ("medium", medium), ("hard", hard)]:
        if _contains_answer(val, word) or "_____" not in val and len(val) < 12:
            cleaned = f"{topic_label} clue ({len(word)} letters): " + _mask_word(title, word)
            if _contains_answer(cleaned, word):
                cleaned = f"{topic_label} news term of {len(word)} letters"
            if key == "easy":
                easy = cleaned
            elif key == "medium":
                medium = cleaned
            else:
                hard = cleaned

    return {
        "easy": easy.strip(),
        "medium": medium.strip(),
        "hard": hard.strip(),
    }


def extract_candidates(
    articles: List[dict],
    min_len: int = 4,
    max_len: int = 8,
    max_per_topic: int = 120,
) -> List[dict]:
    """Extract ranked unique crossword candidates from a day's articles."""
    best_by_answer: Dict[str, dict] = {}

    for art in articles:
        topic = art.get("topic", "other")
        if topic not in ("sports", "entertainment", "current_affairs"):
            continue
        title = art.get("title", "")
        summary = art.get("summary", "")
        url = art.get("url", "")
        pub_date = art.get("published_date", "")
        if not title or not url.startswith("http") or not pub_date:
            continue

        # Gather candidate words from title and summary
        headline_words = set(w.lower() for w in WORD_RE.findall(title))
        full_text = f"{title}. {summary}"
        seen_in_art: Set[str] = set()

        for m in WORD_RE.finditer(full_text):
            raw = m.group(0)
            wl = raw.lower()
            ans = raw.upper()
            if wl in seen_in_art or wl in STOPWORDS:
                continue
            if not (min_len <= len(ans) <= max_len):
                continue
            seen_in_art.add(wl)

            in_headline = wl in headline_words
            # Heuristic for proper nouns (capitalized mid-sentence)
            pos = m.start()
            is_proper = raw[0].isupper() and pos > 0 and full_text[pos - 1] != "." and full_text[pos - 2:pos] != ". "
            score = _score_word(ans, topic, in_headline, is_proper)

            # Prefer candidates that don't overlap a competing article with lower score
            prev = best_by_answer.get(ans)
            if prev is not None and prev["score"] >= score:
                continue

            clues = _make_clue_tiers(raw, topic, title, summary, in_headline)
            # Double check none of the clue tiers contain the answer
            if any(_contains_answer(c, ans) for c in clues.values()):
                continue

            best_by_answer[ans] = {
                "answer": ans,
                "topic": topic,
                "clues": clues,
                "in_headline": in_headline,
                "is_proper": is_proper,
                "score": round(score, 3),
                "source": {
                    "title": title,
                    "url": url,
                    "published_date": pub_date,
                },
                # Full article text passed ONLY to on-topic personas inside PlayerAgent
                "article_text": f"{title}. {summary}".strip(),
            }

    # Keep top max_per_topic per topic so grid search stays fast & diverse
    by_topic: Dict[str, List[dict]] = {"sports": [], "entertainment": [], "current_affairs": []}
    for cand in best_by_answer.values():
        by_topic[cand["topic"]].append(cand)

    out: List[dict] = []
    for t in ("sports", "entertainment", "current_affairs"):
        by_topic[t].sort(key=lambda c: c["score"], reverse=True)
        out.extend(by_topic[t][:max_per_topic])

    return out
