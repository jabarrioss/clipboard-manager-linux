"""
Sensitive Data Detector for clipboard content.

Detects passwords, API keys, tokens, and other sensitive information
using regex patterns and entropy analysis.
"""

import re
import math
import logging
from typing import Dict, List, Any
from collections import Counter


class SensitiveDataDetector:
    """
    Detects sensitive data in clipboard content.
    
    Uses a combination of regex pattern matching and entropy analysis
    to identify potentially sensitive information like passwords, API keys,
    private keys, credit cards, and other credentials.
    
    Attributes:
        PATTERNS: Dictionary of regex patterns for various sensitive data types.
    """
    
    # Regex patterns for common sensitive data types
    PATTERNS: Dict[str, List[str]] = {
        'api_key': [
            r'(?i)(api[_-]?key|apikey)[\s:=]+["\']?([a-zA-Z0-9_\-]{20,})["\']?',
            r'sk-[a-zA-Z0-9]{48}',  # OpenAI API keys
            r'(?i)AIza[0-9A-Za-z\-_]{35}',  # Google API keys
        ],
        'aws_key': [
            r'AKIA[0-9A-Z]{16}',  # AWS Access Key ID
            r'(?i)aws[_-]?secret[_-]?access[_-]?key[\s:=]+["\']?([a-zA-Z0-9/+=]{40})["\']?',
        ],
        'jwt': [
            r'eyJ[a-zA-Z0-9_-]*\.eyJ[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*',
        ],
        'private_key': [
            r'-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----',
            r'-----BEGIN\s+OPENSSH\s+PRIVATE\s+KEY-----',
        ],
        'password_field': [
            r'(?i)(password|passwd|pwd)[\s:=]+["\']?([^\s"\']{6,})["\']?',
        ],
        'credit_card': [
            r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
        ],
        'github_token': [
            r'ghp_[a-zA-Z0-9]{36}',  # GitHub Personal Access Token
            r'gho_[a-zA-Z0-9]{36}',  # GitHub OAuth Token
            r'ghs_[a-zA-Z0-9]{36}',  # GitHub Server-to-Server Token
        ],
        'ssh_key': [
            r'ssh-rsa\s+[A-Za-z0-9+/=]+',
            r'ssh-ed25519\s+[A-Za-z0-9+/=]+',
        ],
        'slack_token': [
            r'xox[pbar]-[0-9]{12}-[0-9]{12}-[a-zA-Z0-9]{24}',
        ],
        'stripe_key': [
            r'sk_live_[0-9a-zA-Z]{24}',
            r'rk_live_[0-9a-zA-Z]{24}',
        ],
    }
    
    @staticmethod
    def calculate_entropy(text: str) -> float:
        """
        Calculate Shannon entropy of a string.
        
        Higher entropy suggests more randomness, which is characteristic
        of generated passwords and tokens.
        
        Args:
            text: String to analyze.
            
        Returns:
            float: Entropy value (bits per character).
            
        Examples:
            >>> SensitiveDataDetector.calculate_entropy("aaa")
            0.0
            >>> SensitiveDataDetector.calculate_entropy("abc123!@#")
            3.0
        """
        if not text:
            return 0.0
        
        counter = Counter(text)
        length = len(text)
        
        entropy = -sum(
            (count / length) * math.log2(count / length)
            for count in counter.values()
        )
        
        return entropy
    
    @classmethod
    def is_high_entropy(cls, text: str, threshold: float = 4.5) -> bool:
        """
        Check if text has high entropy (likely random/generated).
        
        Args:
            text: String to check.
            threshold: Entropy threshold (default 4.5 bits/char).
            
        Returns:
            bool: True if entropy exceeds threshold.
            
        Examples:
            >>> SensitiveDataDetector.is_high_entropy("password123")
            False
            >>> SensitiveDataDetector.is_high_entropy("k$9mP@xL2#qR5")
            True
        """
        if len(text) < 12:
            return False
        
        return cls.calculate_entropy(text) > threshold
    
    @staticmethod
    def _has_password_characteristics(text: str) -> bool:
        """
        Check if text has typical password characteristics.
        
        Looks for mixed case, digits, special characters, and no spaces.
        
        Args:
            text: String to check.
            
        Returns:
            bool: True if text looks like a password.
        """
        if len(text) < 8 or len(text) > 128:
            return False
        
        has_upper = bool(re.search(r'[A-Z]', text))
        has_lower = bool(re.search(r'[a-z]', text))
        has_digit = bool(re.search(r'\d', text))
        has_special = bool(re.search(r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\;/`~]', text))
        no_spaces = ' ' not in text
        
        # Consider it a password if it has 3+ character types and no spaces
        char_types = sum([has_upper, has_lower, has_digit, has_special])
        return char_types >= 3 and no_spaces
    
    @classmethod
    def detect_sensitive_data(cls, text: str) -> Dict[str, Any]:
        """
        Analyze text for sensitive data patterns.
        
        Checks against all known patterns and analyzes entropy to detect
        potentially sensitive information.
        
        Args:
            text: Text to analyze.
            
        Returns:
            dict: Detection results with keys:
                - is_sensitive (bool): Whether sensitive data was detected
                - reasons (list): List of detection reasons
                - confidence (float): Confidence level (0.0-1.0)
                
        Examples:
            >>> result = SensitiveDataDetector.detect_sensitive_data("AKIA1234567890ABCDEF")
            >>> result['is_sensitive']
            True
            >>> 'aws_key' in str(result['reasons'])
            True
        """
        results = {
            'is_sensitive': False,
            'reasons': [],
            'confidence': 0.0
        }
        
        if not text or len(text.strip()) == 0:
            return results
        
        # Check against regex patterns
        for category, patterns in cls.PATTERNS.items():
            for pattern in patterns:
                try:
                    if re.search(pattern, text):
                        results['is_sensitive'] = True
                        results['reasons'].append(f'Matched {category} pattern')
                        results['confidence'] = max(results['confidence'], 0.9)
                        logging.debug(f"Detected {category} in clipboard content")
                        break  # Don't need to check other patterns for same category
                except re.error as e:
                    logging.error(f"Regex error in pattern {pattern}: {e}")
        
        # Check for high entropy strings (likely passwords/tokens)
        words = text.split()
        for word in words:
            if len(word) > 12 and cls.is_high_entropy(word):
                results['is_sensitive'] = True
                results['reasons'].append('High entropy string detected')
                results['confidence'] = max(results['confidence'], 0.7)
                logging.debug("Detected high entropy string in clipboard")
                break
        
        # Check for password-like characteristics
        if cls._has_password_characteristics(text.strip()):
            results['is_sensitive'] = True
            results['reasons'].append('Password-like characteristics')
            results['confidence'] = max(results['confidence'], 0.6)
            logging.debug("Detected password-like text in clipboard")
        
        return results
    
    @classmethod
    def is_sensitive(cls, text: str, threshold: float = 0.6) -> bool:
        """
        Quick check if text is sensitive.
        
        Args:
            text: Text to check.
            threshold: Minimum confidence threshold (default 0.6).
            
        Returns:
            bool: True if text is likely sensitive.
            
        Examples:
            >>> SensitiveDataDetector.is_sensitive("sk-1234567890abcdef")
            True
            >>> SensitiveDataDetector.is_sensitive("Just regular text")
            False
        """
        result = cls.detect_sensitive_data(text)
        return result['is_sensitive'] and result['confidence'] >= threshold
