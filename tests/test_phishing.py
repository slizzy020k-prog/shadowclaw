import pytest
import os
from shadowclaw.tools.phishing import generate_phish_page, send_phish_campaign

def test_generate_phish_page(tmp_path):
    output_dir = tmp_path / "phish"
    service = "TestService"
    result = generate_phish_page(service, str(output_dir))
    
    assert "generated at" in result
    assert os.path.exists(output_dir / f"login_{service.lower()}.html")
    
    with open(output_dir / f"login_{service.lower()}.html", "r") as f:
        content = f.read()
        assert f"Sign in to {service}" in content

def test_send_phish_campaign():
    targets = ["test1@example.com", "test2@example.com"]
    template = "Urgent Alert"
    link = "http://phish.com"
    result = send_phish_campaign(targets, template, link)
    
    assert "sent to 2 targets" in result
    assert link in result
