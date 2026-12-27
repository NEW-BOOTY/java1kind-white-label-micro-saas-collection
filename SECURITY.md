# White-Label Micro-SaaS Collection — Security Policy
**Product ID:** J1K-WMS-012  
Copyright © Devin B. Royal. All Rights Reserved.

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.0.x   | Yes       |

## Reporting

Email: security@java1kind.com

## Security Features

- Passwords hashed with Werkzeug (PBKDF2 + salt)
- CSRF protection on all state-changing forms (Flask-WTF)
- Session management via Flask-Login
- SQLite database stored in user home directory
- Secret key configurable via environment variable

Copyright © Devin B. Royal. All Rights Reserved.
