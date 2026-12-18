# Security Policy

- This repository contains **zero credentials, API keys, or Earthdata tokens** and must remain that way.
- The web verifier (`web/`) runs 100% client-side with a strict Content Security Policy allowing outbound connections only to `https://gea.esac.esa.int` (live optional TAP lookup) and Google Fonts.
- Report any security or data-integrity issue via GitHub Issues (never post personal credentials in issue threads).
