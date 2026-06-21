"""
Tests for Data Minimization Validator.
100% test coverage with >= 15 adversarial test cases.
"""
import pytest
from server.api.validators import validate_data_minimization

def test_valid_metadata():
    metadata = {"meeting_name": "QBR Sync", "subject": "Invoice", "nested": {"count": 4}}
    assert validate_data_minimization(metadata) == metadata

def test_none_metadata():
    assert validate_data_minimization(None) is None

def test_case_01_body_key():
    with pytest.raises(ValueError, match="Contains banned free-text content field 'body'"):
        validate_data_minimization({"body": "secret text"})

def test_case_02_content_key():
    with pytest.raises(ValueError): validate_data_minimization({"content": "text"})

def test_case_03_text_key():
    with pytest.raises(ValueError): validate_data_minimization({"text": "text"})

def test_case_04_message_key():
    with pytest.raises(ValueError): validate_data_minimization({"message": "text"})

def test_case_05_transcript_key():
    with pytest.raises(ValueError): validate_data_minimization({"transcript": "text"})

def test_case_06_snippet_key():
    with pytest.raises(ValueError): validate_data_minimization({"snippet": "text"})

def test_case_07_html_key():
    with pytest.raises(ValueError): validate_data_minimization({"html": "text"})

def test_case_08_attachment_key():
    with pytest.raises(ValueError): validate_data_minimization({"attachment": "text"})

def test_case_09_raw_key():
    with pytest.raises(ValueError): validate_data_minimization({"raw": "text"})

def test_case_10_notes_key():
    with pytest.raises(ValueError): validate_data_minimization({"notes": "text"})

def test_case_11_case_insensitivity():
    with pytest.raises(ValueError, match="Contains banned free-text content field 'BoDy'"):
        validate_data_minimization({"BoDy": "text"})

def test_case_12_nested_banned_key():
    with pytest.raises(ValueError):
        validate_data_minimization({"context": {"inner": {"transcript": "x"}}})

def test_case_13_array_banned_key():
    with pytest.raises(ValueError):
        validate_data_minimization({"participants": [{"email": "a@a.com"}, {"message": "hi"}]})

def test_case_14_exact_length_boundary():
    # 150 chars should pass
    validate_data_minimization({"subject": "a" * 150})
    
def test_case_15_length_violation_smuggling():
    # 151 chars should fail
    with pytest.raises(ValueError, match="exceeds maximum allowed length"):
        validate_data_minimization({"subject": "a" * 151})

def test_case_16_nested_length_violation():
    with pytest.raises(ValueError):
        validate_data_minimization({"metadata": {"internal_notes": "a" * 151}})
        
def test_case_17_array_length_violation():
    with pytest.raises(ValueError):
        validate_data_minimization({"items": [{"name": "a" * 151}]})
