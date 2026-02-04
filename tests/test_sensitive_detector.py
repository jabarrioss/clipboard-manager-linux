"""
Tests for sensitive data detector.
"""

import pytest
from clipboardmanager.security.sensitive_detector import SensitiveDataDetector


class TestSensitiveDataDetector:
    """Test suite for SensitiveDataDetector."""
    
    @pytest.mark.parametrize("content,expected", [
        # API Keys
        ("AKIA1234567890ABCDEF", True),  # AWS
        ("sk-abcdefghijklmnopqrstuvwxyz1234567890ABCDEFGHIJKL", True),  # OpenAI
        ("ghp_1234567890abcdefghijklmnopqrstuvwxyz", True),  # GitHub
        
        # Credit cards
        ("4532-1488-0343-6467", True),
        ("4532148803436467", True),
        
        # Private keys
        ("-----BEGIN RSA PRIVATE KEY-----", True),
        ("-----BEGIN OPENSSH PRIVATE KEY-----", True),
        
        # SSH keys
        ("ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQ...", True),
        
        # JWT
        ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c", True),
        
        # Safe content
        ("Just regular text", False),
        ("Meeting at 3:45 PM", False),
        ("Order #12345", False),
        ("https://example.com", False),
    ])
    def test_detect_patterns(self, content, expected):
        """Test detection of various sensitive patterns."""
        detector = SensitiveDataDetector()
        result = detector.detect_sensitive_data(content)
        assert result['is_sensitive'] == expected
    
    def test_calculate_entropy(self):
        """Test entropy calculation."""
        detector = SensitiveDataDetector()
        
        # Low entropy (repeated characters)
        assert detector.calculate_entropy("aaaaaa") < 1.0
        
        # High entropy (random-looking)
        assert detector.calculate_entropy("k$9mP@xL2#qR5") > 3.0
    
    def test_is_high_entropy(self):
        """Test high entropy detection."""
        detector = SensitiveDataDetector()
        
        # Too short
        assert not detector.is_high_entropy("abc")
        
        # Low entropy
        assert not detector.is_high_entropy("password123password")
        
        # High entropy
        assert detector.is_high_entropy("k$9mP@xL2#qR5nT8vW3")
    
    def test_password_characteristics(self):
        """Test password-like characteristics."""
        detector = SensitiveDataDetector()
        
        # Has password characteristics
        assert detector._has_password_characteristics("MyP@ssw0rd123")
        
        # Too simple
        assert not detector._has_password_characteristics("password")
        
        # Has spaces (not typical for passwords)
        assert not detector._has_password_characteristics("My Password 123")
    
    def test_empty_content(self):
        """Test handling of empty content."""
        detector = SensitiveDataDetector()
        
        result = detector.detect_sensitive_data("")
        assert not result['is_sensitive']
        
        result = detector.detect_sensitive_data("   ")
        assert not result['is_sensitive']
    
    def test_is_sensitive_convenience_method(self):
        """Test convenience method for checking sensitivity."""
        detector = SensitiveDataDetector()
        
        assert detector.is_sensitive("AKIA1234567890ABCDEF")
        assert not detector.is_sensitive("Regular text")
