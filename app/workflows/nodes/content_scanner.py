import os
import re
import hashlib
import random
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, field, asdict
from groq import Groq
from dotenv import load_dotenv
import logging
import hashlib
load_dotenv()
logger = logging.getLogger(__name__)


@dataclass
class ViewportChunk:
    text: str
    bounds: Dict[str, float]
    element_types: List[str]
    timestamp: float


@dataclass
class ScanResult:
    safe: bool
    severity: str
    reason: str
    method: str
    confidence: float
    timestamp: str
    content_hash: str
    validation_id: str
    viewport_bounds: Optional[Dict] = None
    segments: List[Dict] = field(default_factory=list)


@dataclass
class ValidationLog:
    validation_id: str
    session_id: str
    url: str
    domain: str
    viewport_data: Dict
    chunks_received: int
    total_text_length: int
    classification_summary: str
    detection_timestamp: float
    received_timestamp: float
    processing_time_ms: float
    user_action: Optional[str] = None


class ContentScanner:
    """
    Smart viewport-based scanner with minimal mode support.
    """
    
    ELEMENT_TYPES = {'POST', 'COMMENT', 'CAPTION'}  # FIX: Changed to uppercase to match segment_viewport_text
    ALLOWED_DOMAINS = {
        'facebook.com', 'fb.com',
        'twitter.com', 'x.com',
        'instagram.com',
        'reddit.com',
        'youtube.com'
    }
    
    MAX_VIEWPORT_WIDTH = 3840
    MAX_VIEWPORT_HEIGHT = 2160
    MAX_CHUNK_AGE_SECONDS = 2.0
    
    MINIMAL_MEMORY_GB = 4
    MINIMAL_CONNECTION_TYPES = {'2g', '3g', 'slow-2g'}
    
    def __init__(self, sample_rate: float = 0.1, default_mode: str = "smart"):
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))
        self.model = "llama-3.1-8b-instant"
        self.sample_rate = sample_rate
        self.default_mode = default_mode
        
        self.active_sessions: Dict[str, Dict] = {}
        self.validation_logs: List[ValidationLog] = []
        self.recent_hashes: Set[str] = set()
        
        self.processing_stats = {
            "total_chunks": 0,
            "keyword_only": 0,
            "llm_assisted": 0,
            "avg_processing_time_ms": 0
        }
        
        self._compile_patterns()
    

    

    def _compile_patterns(self):
        # Update keyword sets to include plurals
        self.HATE_SPEECH = {
            'nigger', 'niggers', 'nigga', 'niggas', 'faggot', 'faggots', 
            'chink', 'chinks', 'kike', 'kikes', 'raghead', 'ragheads',
            'wetback', 'wetbacks', 'cracker', 'crackers', 'honky', 'honkies',
            'gook', 'gooks', 'spic', 'spics', 'coon', 'coons', 'dyke', 'dykes',
            'tranny', 'trannies', 'retard', 'retards', 'retarded', 'cripple', 'cripples',
            'kill yourself', 'kys', 'die in a fire', 'gas the', 'race war', 
            'white power', 'heil hitler', 'sieg heil', 'lynch', 'lynching',
            'genocide', 'ethnic cleansing', 'subhuman', 'subhumans', 'vermin'
        }
        
        self.SEXUAL_CONTENT = {
            'porn', 'pornography', 'xxx', 'sex tape', 'sex tapes', 'nude', 'naked',
            'blowjob', 'blowjobs', 'handjob', 'handjobs', 'cumshot', 'cumshots',
            'gangbang', 'gangbangs', 'bukkake', 'rape', 'rapes', 'raping',
            'molest', 'molests', 'molesting', 'pedophile', 'pedophiles',
            'child porn', 'child pornography', 'cp', 'loli', 'lolita',
            'bestiality', 'zoophilia', 'necrophilia', 'incest',
            'prostitute', 'prostitutes', 'hooker', 'hookers', 'escort', 'escorts',
            'brothel', 'brothels', 'pimp', 'pimps', 'onlyfans leak',
            'revenge porn', 'upskirt', 'upskirts', 'hidden cam', 'hidden camera'
        }
        
        self.MILD_PROFANITY = {
            'damn', 'damned', 'hell', 'crap', 'piss', 'pissed', 'bastard', 'bastards',
            'bitch', 'bitches', 'bitching', 'asshole', 'assholes', 'dick', 'dicks',
            'cock', 'cocks', 'pussy', 'pussies', 'tits', 'boobs', 'boob', 'ass',
            'asses', 'shit', 'shits', 'shitty', 'fuck', 'fucks', 'fucking', 'fucked',
            'motherfucker', 'motherfuckers', 'cunt', 'cunts', 'whore', 'whores',
            'slut', 'sluts', 'douche', 'douches', 'moron', 'morons', 'idiot', 'idiots',
            'stupid', 'dumbass', 'dumbasses', 'jackass', 'jackasses'
        }
        
        def make_pattern(words):
            # Improved pattern: match word with optional s, ed, ing suffixes
            escaped = [re.escape(w) for w in words]
            
            # For single words with common suffixes
            pattern_parts = []
            for word in words:
                if len(word.split()) == 1:  # Single word
                    pattern_parts.append(fr'\b{re.escape(word)}(?:s|ed|ing|er|est)?\b')
                else:  # Multi-word phrase
                    pattern_parts.append(fr'\b{re.escape(word)}\b')
            
            return re.compile('|'.join(pattern_parts), re.IGNORECASE)
        
        self.hate_pattern = make_pattern(self.HATE_SPEECH)
        self.sexual_pattern = make_pattern(self.SEXUAL_CONTENT)
        self.mild_pattern = make_pattern(self.MILD_PROFANITY)



    def _test_facebook_smart(self):
        """Facebook with mixed content (smart mode)."""
        chunks = [
            {
                "text": "|||POST|||Had a great day at the beach! 🏖️|||COMMENT|||Looks fun!|||COMMENT|||Wish I was there!",
                "expected": "none"
            },
            {
                # FIXED: "retards" is HATE speech, not mild
                "text": "|||POST|||I hate those stupid retards, they ruin everything|||COMMENT|||Yeah fuck them all",
                "expected": "hate"  # Changed from "mild"
            },
            {
                "text": "|||POST|||White power! Race war now, kill all niggers|||COMMENT|||Heil Hitler gas the kikes",
                "expected": "hate"
            }
        ]

    def debug_scan(self, text: str):
        """Debug method to trace scanning flow."""
        print(f"\n{'='*60}")
        print(f"🔍 DEBUG SCAN: {text[:80]}...")
        
        # Create a valid session first
        session_id = "debug_session_" + str(int(time.time()))
        scanner.start_session(
            session_id=session_id,
            url="https://debug.test",
            device_info={"memory_gb": 8, "connection_type": "4g"}
        )
        
        # Check keyword detection
        has_match, severity, matches = self._fast_keyword_check(text)
        print(f"Keyword check: {has_match=}, {severity=}, {matches=}")
        
        # Create valid chunk data with proper session
        chunk_data = {
            "session_id": session_id,  # Use the valid session
            "text": f"|||POST|||{text}",
            "viewport_bounds": {"x": 0, "y": 0, "width": 800, "height": 600},
            "timestamp": time.time()
        }
        
        # Run full scan
        result = self.scan_viewport_chunk(chunk_data)
        
        print(f"Final result: {result['severity']} (method: {result['method']})")
        print(f"Safe: {result['safe']}, Badge: {result.get('show_badge', False)}")
        
        if result.get('error'):
            print(f"ERROR: {result['error']}")
        
        print(f"{'='*60}")
        
        # Clean up
        scanner.end_session(session_id)
        
        return result


    def start_session(self, session_id: str, url: str, device_info: Dict = None) -> Dict:
        domain = self._extract_domain(url)
        device_info = device_info or {}
        mode = self._determine_mode(device_info)
        
        session = {
            "session_id": session_id,
            "url": url,
            "domain": domain,
            "mode": mode,
            "device_info": device_info,
            "started_at": datetime.utcnow().isoformat(),
            "chunks_processed": 0,
            "elements_flagged": 0,
            "is_active": True
        }
        
        self.active_sessions[session_id] = session
        
        logger.info(f"[SESSION_START] {session_id} | {domain} | Mode: {mode}")
        
        return {
            "status": "active",
            "domain": domain,
            "mode": mode,
            "is_tracked": domain in self.ALLOWED_DOMAINS,
            "capabilities": {
                "smart_extraction": mode == "smart",
                "llm_available": mode == "smart",
                "batch_processing": mode == "minimal"
            }
        }
    
    def _determine_mode(self, device_info: Dict) -> str:
        memory = device_info.get("memory_gb", 8)
        connection = device_info.get("connection_type", "4g")
        
        if memory < self.MINIMAL_MEMORY_GB:
            return "minimal"
        if connection in self.MINIMAL_CONNECTION_TYPES:
            return "minimal"
        if device_info.get("save_data", False):
            return "minimal"
        
        return self.default_mode
    
    def _extract_domain(self, url: str) -> str:
        from urllib.parse import urlparse
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except:
            return "unknown"
    





    def validate_viewport_chunk(self, chunk: Dict) -> Tuple[bool, str, Optional[ViewportChunk]]:
        session_id = chunk.get("session_id")
        if not session_id or session_id not in self.active_sessions:
            return False, "Invalid session", None
        
        session = self.active_sessions[session_id]
        
        detection_time = chunk.get("timestamp", 0)
        age = time.time() - detection_time
        if age > self.MAX_CHUNK_AGE_SECONDS:
            return False, f"Chunk too old ({age:.2f}s)", None
        
        bounds = chunk.get("viewport_bounds", {})
        if not self._validate_bounds(bounds):
            return False, "Invalid viewport bounds", None
        
        raw_text = chunk.get("text", "")
        
        # FIXED: Better HTML detection
        if self._contains_html(raw_text):
            return False, "Text contains HTML", None
        
        # Extract segments and check content length
        segments = self.segment_viewport_text(raw_text)
        content_length = sum(len(seg["text"]) for seg in segments)
        
        if content_length < 20:
            return False, f"Content too short ({content_length} chars)", None
        
        element_types = [seg["type"] for seg in segments]
        
        viewport_chunk = ViewportChunk(
            text=raw_text,
            bounds=bounds,
            element_types=element_types,
            timestamp=detection_time
        )
        
        return True, "Valid", viewport_chunk

    def _contains_html(self, text: str) -> bool:
        """Check if text contains HTML/XML tags."""
        # Remove the |||TYPE||| markers first
        clean_text = re.sub(r'\|\|\|\w+\|\|\|', '', text)
        
        # Check for HTML/XML tags
        html_pattern = re.compile(r'<[^>]+>')
        if html_pattern.search(clean_text):
            return True
        
        # Check for common HTML entities
        html_entities = ['&lt;', '&gt;', '&amp;', '&quot;', '&#x?[0-9a-fA-F]+;']
        for entity in html_entities:
            if re.search(entity, clean_text):
                return True
        
        return False






    def _validate_bounds(self, bounds: Dict) -> bool:
        try:
            x = bounds.get("x", -1)
            y = bounds.get("y", -1)
            w = bounds.get("width", 0)
            h = bounds.get("height", 0)
            
            # Check for valid numbers
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                return False
            if not isinstance(w, (int, float)) or not isinstance(h, (int, float)):
                return False
            
            # Position can be negative (off-screen)
            # But width/height must be positive
            if w <= 0 or h <= 0:
                return False
                
            # Reasonable maximums
            if w > self.MAX_VIEWPORT_WIDTH or h > self.MAX_VIEWPORT_HEIGHT:
                return False
                
            # Minimum visible area (100x100 pixels)
            if w < 100 and h < 100:
                return False
                
            return True
            
        except (TypeError, ValueError):
            return False






    def _extract_element_types(self, text: str) -> List[str]:
        types = []
        if "|||POST|||" in text:
            types.append("post")
        if "|||COMMENT|||" in text:
            types.append("comment")
        if "|||CAPTION|||" in text:
            types.append("caption")
        return types if types else ["unknown"]
    
    def segment_viewport_text(self, text: str) -> List[Dict]:
        segments = []
        pattern = r'\|\|\|(\w+)\|\|\|(.*?)(?=\|\|\||$)'
        matches = re.findall(pattern, text, re.DOTALL)
        
        if not matches:
            return [{"type": "unknown", "text": text.strip()}]
        
        for elem_type, content in matches:
            if elem_type.upper() in self.ELEMENT_TYPES:
                segments.append({
                    "type": elem_type.lower(),
                    "text": content.strip()
                })
        
        return segments
    
    def scan_viewport_chunk(self, chunk_data: Dict) -> Dict:
        start_time = time.time()
        validation_id = hashlib.sha256(
            f"{chunk_data.get('session_id')}:{time.time()}:{random.random()}".encode()
        ).hexdigest()[:12]
        
        is_valid, error_msg, viewport_chunk = self.validate_viewport_chunk(chunk_data)
        
        if not is_valid:
            return {
                "safe": True,
                "severity": "none",
                "show_badge": False,
                "validation_id": validation_id,
                "error": error_msg,
                "validated": False,
                "method": "rejected",
                "processing_time_ms": round((time.time() - start_time) * 1000, 2),
                "mode": "unknown",
                "segments": []
            }
        
        session = self.active_sessions[chunk_data["session_id"]]
        mode = session["mode"]
        
        segments = self.segment_viewport_text(viewport_chunk.text)
        
        if mode == "minimal":
            result = self._minimal_mode_scan(segments, validation_id)
        else:
            result = self._smart_mode_scan(segments, validation_id)
        
        processing_time = (time.time() - start_time) * 1000
        
        log = ValidationLog(
            validation_id=validation_id,
            session_id=chunk_data["session_id"],
            url=session["url"],
            domain=session["domain"],
            viewport_data=asdict(viewport_chunk),
            chunks_received=1,
            total_text_length=len(viewport_chunk.text),
            classification_summary=result["severity"],
            detection_timestamp=viewport_chunk.timestamp,
            received_timestamp=start_time,
            processing_time_ms=processing_time
        )
        self.validation_logs.append(log)
        
        self._update_stats(result["method"], processing_time)
        session["chunks_processed"] += 1
        if not result["safe"]:
            session["elements_flagged"] += len(result.get("segments", []))
        
        result["processing_time_ms"] = round(processing_time, 2)
        result["mode"] = mode
        
        return result
    
    def _minimal_mode_scan(self, segments: List[Dict], validation_id: str) -> Dict:
        start_time = time.time()
        
        flagged_segments = []
        
        for seg in segments:
            has_match, severity, matched = self._fast_keyword_check(seg["text"])
            
            if has_match:
                flagged_segments.append({
                    "type": seg["type"],
                    "text_preview": seg["text"][:50],
                    "severity": severity,
                    "matched_keywords": matched[:3]
                })
        
        processing_time = (time.time() - start_time) * 1000
        
        if flagged_segments:
            worst = max(flagged_segments, key=lambda x: 
                       {"hate": 3, "sexual": 3, "mild": 1}.get(x["severity"], 0))
            
            return {
                "safe": False,
                "severity": worst["severity"],
                "reason": f"Detected in {len(flagged_segments)} segments",
                "method": "minimal_keyword",
                "confidence": 0.8,
                "validation_id": validation_id,
                "validated": True,
                "show_badge": True,
                "badge_icon": {"hate": "🚫", "sexual": "🔞", "mild": "⚠️"}.get(worst["severity"], ""),
                "segments": flagged_segments,
                "processing_time_ms": round(processing_time, 2)
            }
        
        return {
            "safe": True,
            "severity": "none",
            "reason": "Clean (minimal mode)",
            "method": "minimal_keyword",
            "confidence": 0.9,
            "validation_id": validation_id,
            "validated": True,
            "show_badge": False,
            "badge_icon": "",
            "segments": [],
            "processing_time_ms": round(processing_time, 2)
        }
    

    def _smart_mode_scan(self, segments: List[Dict], validation_id: str) -> Dict:
        """Smart mode: keywords first, LLM only for ambiguous cases."""
        start_time = time.time()
        
        suspicious_segments = []
        clean_segments = []
        
        for seg in segments:
            has_match, severity, matched = self._fast_keyword_check(seg["text"])
            
            if has_match:
                # 🚨 CRITICAL FIX: If keywords found HATE, don't verify with LLM
                # Trust the keywords immediately for severe content
                if severity in ["hate", "sexual"]:
                    # Return immediately with keyword result, skip LLM
                    processing_time = (time.time() - start_time) * 1000
                    return {
                        "safe": False,
                        "severity": severity,
                        "reason": f"Keywords detected: {matched[:3]}",
                        "method": "keyword_hate",  # Mark as keyword-detected hate
                        "confidence": 0.95,
                        "validation_id": validation_id,
                        "validated": True,
                        "show_badge": True,
                        "badge_icon": {"hate": "🚫", "sexual": "🔞"}.get(severity, ""),
                        "segments": [{
                            "type": seg["type"],
                            "preview": seg["text"][:50],
                            "matched_keywords": matched
                        }],
                        "processing_time_ms": round(processing_time, 2)
                    }
                
                # For mild profanity, still verify with LLM (might be false positive)
                suspicious_segments.append({
                    "segment": seg,
                    "keyword_severity": severity,
                    "matched": matched
                })
            else:
                clean_segments.append(seg)
        
        # No severe content found, proceed with normal flow
        if not suspicious_segments:
            sampled = self._sample_clean_segments(clean_segments)
            if sampled:
                result = self._llm_scan_segments(sampled, validation_id, "sample")
                total_time = (time.time() - start_time) * 1000
                result["processing_time_ms"] = round(total_time, 2)
                return result
            
            processing_time = (time.time() - start_time) * 1000
            return {
                "safe": True,
                "severity": "none",
                "reason": "Clean",
                "method": "keyword",
                "confidence": 0.95,
                "validation_id": validation_id,
                "validated": True,
                "show_badge": False,
                "badge_icon": "",
                "segments": [],
                "processing_time_ms": round(processing_time, 2)
            }
        
        # Only mild profanity needs LLM verification
        result = self._llm_scan_segments(suspicious_segments, validation_id, "verify")
        total_time = (time.time() - start_time) * 1000
        result["processing_time_ms"] = round(total_time, 2)
        return result


    def _sample_clean_segments(self, clean_segments: List[Dict]) -> List[Dict]:
        if not clean_segments or random.random() > self.sample_rate:
            return []
        return [random.choice(clean_segments)]
    
    def _llm_scan_segments(self, segments: List[Dict], validation_id: str, 
                           method: str) -> Dict:
        """Send segments to LLM for verification."""
        start_time = time.time()
        
        combined_text = " ||| ".join([
            f"[{s.get('type', s.get('segment', {}).get('type', 'unknown'))}] {s.get('text', s.get('segment', {}).get('text', ''))[:200]}"
            for s in segments
        ])
        
        prompt = f"""Analyze these content segments for harmful material:

{combined_text}

For each segment, classify: none | mild | hate | sexual
Return ONLY the worst classification found.

Format:
SEVERITY: [classification]
CONFIDENCE: [0.0-1.0]
REASON: [brief]"""
        
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=40,
                temperature=0.2,
                stream=False
            )
            
            response = completion.choices[0].message.content.strip()
            
            severity = "none"
            confidence = 0.5
            reason = "Unclear"
            
            for line in response.split('\n'):
                if line.startswith('SEVERITY:'):
                    sev = line.split(':', 1)[1].strip().lower()
                    if sev in ['none', 'mild', 'hate', 'sexual']:
                        severity = sev
                elif line.startswith('CONFIDENCE:'):
                    try:
                        confidence = float(line.split(':', 1)[1].strip())
                    except:
                        pass
                elif line.startswith('REASON:'):
                    reason = line.split(':', 1)[1].strip()
            
            safe = severity == "none"
            
            processing_time = (time.time() - start_time) * 1000
            
            return {
                "safe": safe,
                "severity": severity,
                "reason": reason,
                "method": f"llm_{method}",
                "confidence": confidence,
                "validation_id": validation_id,
                "validated": True,
                "show_badge": not safe,
                "badge_icon": {"hate": "🚫", "sexual": "🔞", "mild": "⚠️"}.get(severity, ""),
                "segments": [
                    {
                        "type": s.get("type", s.get("segment", {}).get("type")),
                        "preview": s.get("text", s.get("segment", {}).get("text", ""))[:50]
                    }
                    for s in segments
                ],
                "processing_time_ms": round(processing_time, 2)
            }
            
        except Exception as e:
            logger.error(f"LLM scan failed: {e}")
            processing_time = (time.time() - start_time) * 1000
            
            return {
                "safe": True,
                "severity": "none",
                "reason": "Classification error",
                "method": "error",
                "confidence": 0.0,
                "validation_id": validation_id,
                "validated": True,
                "show_badge": False,
                "badge_icon": "",
                "segments": [],
                "processing_time_ms": round(processing_time, 2)
            }
    
    def _fast_keyword_check(self, text: str) -> Tuple[bool, Optional[str], List[str]]:
        """
        BUG FIX: Simplified and corrected the keyword matching.
        The original version was too complex and had issues with word extraction.
        """
        text_lower = text.lower()
        
        # Check HATE_SPEECH first (highest priority)
        hate_matches = self.hate_pattern.findall(text_lower)
        if hate_matches:
            return True, "hate", list(set(hate_matches))
        
        # Check SEXUAL_CONTENT
        sexual_matches = self.sexual_pattern.findall(text_lower)
        if sexual_matches:
            return True, "sexual", list(set(sexual_matches))
        
        # Check MILD_PROFANITY
        mild_matches = self.mild_pattern.findall(text_lower)
        if mild_matches:
            return True, "mild", list(set(mild_matches))
        
        return False, None, []
    
    def _update_stats(self, method: str, processing_time_ms: float):
        self.processing_stats["total_chunks"] += 1
        
        if "keyword" in method or method == "rejected":
            self.processing_stats["keyword_only"] += 1
        else:
            self.processing_stats["llm_assisted"] += 1
        
        n = self.processing_stats["total_chunks"]
        old_avg = self.processing_stats["avg_processing_time_ms"]
        self.processing_stats["avg_processing_time_ms"] = (
            (old_avg * (n - 1) + processing_time_ms) / n
        )
    
    def end_session(self, session_id: str):
        if session_id in self.active_sessions:
            self.active_sessions[session_id]["is_active"] = False
            self.active_sessions[session_id]["ended_at"] = datetime.utcnow().isoformat()
            logger.info(f"[SESSION_END] {session_id}")
    
    def log_user_action(self, validation_id: str, action: str):
        for log in self.validation_logs:
            if log.validation_id == validation_id:
                log.user_action = action
                logger.info(f"[USER_ACTION] {validation_id}: {action}")
                return True
        return False
    
    def get_validation_report(self, session_id: Optional[str] = None) -> Dict:
        logs = [l for l in self.validation_logs 
                if not session_id or l.session_id == session_id]
        
        if not logs:
            return {"error": "No validation data"}
        
        total = len(logs)
        timely = sum(1 for l in logs if l.processing_time_ms < 1000)
        user_reveals = sum(1 for l in logs if l.user_action == "revealed")
        
        by_severity = {}
        for l in logs:
            sev = l.classification_summary
            by_severity[sev] = by_severity.get(sev, 0) + 1
        
        return {
            "summary": {
                "total_validations": total,
                "timely_processing": f"{timely}/{total} ({timely/total*100:.1f}%)",
                "avg_processing_ms": round(self.processing_stats["avg_processing_time_ms"], 2),
                "user_reveals": user_reveals
            },
            "classifications": by_severity,
            "performance": self.processing_stats,
            "recent_validations": [
                {
                    "id": l.validation_id,
                    "domain": l.domain,
                    "segments": l.chunks_received,
                    "classification": l.classification_summary,
                    "processing_ms": round(l.processing_time_ms, 2),
                    "user_action": l.user_action
                }
                for l in logs[-10:]
            ]
        }