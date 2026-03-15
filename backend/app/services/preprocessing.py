"""
ADEGuard - Text Preprocessing Service
Cleans and normalizes medical text for NLP processing
"""

import re
from typing import List, Tuple, Optional
from loguru import logger


class TextPreprocessor:
    """Text preprocessing for medical narratives."""
    
    def __init__(self):
        # Common medical abbreviations
        self.abbreviations = {
            "pt": "patient",
            "pts": "patients",
            "hx": "history",
            "dx": "diagnosis",
            "rx": "prescription",
            "tx": "treatment",
            "sx": "symptoms",
            "yo": "year old",
            "y/o": "year old",
            "w/": "with",
            "w/o": "without",
            "b/l": "bilateral",
            "c/o": "complaining of",
            "s/p": "status post",
            "n/v": "nausea and vomiting",
            "h/a": "headache",
            "sob": "shortness of breath",
            "cp": "chest pain",
            "abd": "abdominal",
            "approx": "approximately",
            "temp": "temperature",
            "bp": "blood pressure",
            "hr": "heart rate",
            "rr": "respiratory rate",
            "im": "intramuscular",
            "iv": "intravenous",
            "po": "by mouth",
            "prn": "as needed",
            "bid": "twice daily",
            "tid": "three times daily",
            "qid": "four times daily",
            "qd": "once daily",
            "hs": "at bedtime",
            "ac": "before meals",
            "pc": "after meals",
        }
        
        # Severity-related terms for extraction
        self.severity_modifiers = {
            "mild": ["mild", "slight", "minor", "minimal", "light", "low-grade"],
            "moderate": ["moderate", "medium", "intermediate", "considerable"],
            "severe": ["severe", "serious", "extreme", "intense", "acute", "critical", 
                      "life-threatening", "significant", "major", "serious", "bad", "terrible"]
        }
        
        # Duration modifiers
        self.duration_modifiers = {
            "acute": ["acute", "sudden", "abrupt", "immediate", "rapid"],
            "chronic": ["chronic", "persistent", "ongoing", "long-term", "prolonged", "continuous"]
        }
        
        logger.info("TextPreprocessor initialized")
    
    def clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Raw input text
            
        Returns:
            Cleaned text
        """
        if not text or not isinstance(text, str):
            return ""
        
        # Convert to lowercase for processing but keep original case info
        cleaned = text
        
        # Remove excessive whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Remove special characters but keep medical punctuation
        cleaned = re.sub(r'[^\w\s\-\./,;:\(\)]', ' ', cleaned)
        
        # Normalize whitespace again
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        return cleaned
    
    def expand_abbreviations(self, text: str) -> str:
        """
        Expand common medical abbreviations.
        
        Args:
            text: Input text with abbreviations
            
        Returns:
            Text with expanded abbreviations
        """
        if not text:
            return ""
        
        words = text.split()
        expanded_words = []
        
        for word in words:
            word_lower = word.lower().strip('.,;:')
            if word_lower in self.abbreviations:
                expanded_words.append(self.abbreviations[word_lower])
            else:
                expanded_words.append(word)
        
        return ' '.join(expanded_words)
    
    def extract_modifiers(self, text: str) -> dict:
        """
        Extract severity and duration modifiers from text.
        
        Args:
            text: Input text
            
        Returns:
            Dictionary with modifier information
        """
        text_lower = text.lower()
        
        modifiers = {
            "intensity": None,
            "duration": None,
            "frequency": None
        }
        
        # Check for severity modifiers
        for severity, terms in self.severity_modifiers.items():
            for term in terms:
                if term in text_lower:
                    modifiers["intensity"] = severity
                    break
            if modifiers["intensity"]:
                break
        
        # Check for duration modifiers
        for duration, terms in self.duration_modifiers.items():
            for term in terms:
                if term in text_lower:
                    modifiers["duration"] = duration
                    break
            if modifiers["duration"]:
                break
        
        return modifiers
    
    def extract_age(self, text: str) -> Optional[float]:
        """
        Extract patient age from text if mentioned.
        
        Args:
            text: Input text
            
        Returns:
            Age in years or None
        """
        # Pattern: "45 year old", "45-year-old", "45 y/o", "45yo"
        patterns = [
            r'(\d+)\s*(?:year|yr|y)[\s\-]*old',
            r'(\d+)\s*y/?o\b',
            r'age[:\s]+(\d+)',
            r'(\d+)\s*(?:month|mo)[\s\-]*old',  # For infants
        ]
        
        text_lower = text.lower()
        
        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                age = float(match.group(1))
                # Convert months to years for infants
                if 'month' in pattern or 'mo' in pattern:
                    age = age / 12
                return age
        
        return None
    
    def get_age_group(self, age: Optional[float]) -> str:
        """
        Categorize age into groups.
        
        Args:
            age: Age in years
            
        Returns:
            Age group string
        """
        if age is None:
            return "unknown"
        
        if age < 0:
            return "unknown"
        elif age <= 2:
            return "infant"
        elif age <= 12:
            return "child"
        elif age <= 17:
            return "adolescent"
        elif age <= 64:
            return "adult"
        else:
            return "elderly"
    
    def preprocess(self, text: str, expand_abbrev: bool = True) -> dict:
        """
        Full preprocessing pipeline.
        
        Args:
            text: Raw input text
            expand_abbrev: Whether to expand abbreviations
            
        Returns:
            Dictionary with preprocessed data
        """
        # Clean text
        cleaned = self.clean_text(text)
        
        # Expand abbreviations if requested
        if expand_abbrev:
            processed = self.expand_abbreviations(cleaned)
        else:
            processed = cleaned
        
        # Extract modifiers
        modifiers = self.extract_modifiers(text)
        
        # Extract age if present
        extracted_age = self.extract_age(text)
        
        return {
            "original": text,
            "cleaned": cleaned,
            "processed": processed,
            "modifiers": modifiers,
            "extracted_age": extracted_age,
            "age_group": self.get_age_group(extracted_age)
        }


# Global instance
preprocessor = TextPreprocessor()


def preprocess_text(text: str, expand_abbrev: bool = True) -> dict:
    """Convenience function for text preprocessing."""
    return preprocessor.preprocess(text, expand_abbrev)