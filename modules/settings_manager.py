"""
Settings Manager
Saves the email settings entered on the Settings page into settings.json,
so nothing needs to be changed in the code.
Environment variables (used on Vercel) replace the defaults below.
"""
import json
import os

DEFAULT_SETTINGS = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "sender_email": "",
    "sender_password": "",
    "receiver_email": "",
    "default_threshold": 10,
    "auto_alert": False,  # send alert automatically after each upload
}

# setting name -> environment variable name
ENV_VARS = {
    "smtp_server": "SMTP_SERVER",
    "smtp_port": "SMTP_PORT",
    "sender_email": "SENDER_EMAIL",
    "sender_password": "SENDER_PASSWORD",
    "receiver_email": "RECEIVER_EMAIL",
}


class SettingsManager:
    def __init__(self, file_path):
        self.file_path = file_path

    def load(self):
        """Read settings from file. Missing values use environment variables, then defaults."""
        settings = DEFAULT_SETTINGS.copy()
        for name, env_name in ENV_VARS.items():
            if os.environ.get(env_name):
                settings[name] = os.environ[env_name].strip()
        if os.path.exists(self.file_path):
            with open(self.file_path, "r") as f:
                settings.update(json.load(f))
        return settings

    def save(self, new_settings):
        settings = self.load()
        settings.update(new_settings)
        with open(self.file_path, "w") as f:
            json.dump(settings, f, indent=4)
        return settings
