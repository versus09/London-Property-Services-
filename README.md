# London Property Services — Render static site

Four-page static website prepared for the agreed Wix-to-Render migration.

Files:
- index.html — Home, How It Works and FAQs
- about.html — About Us
- services.html — Services
- contact.html — quote enquiry form
- styles.css
- contact.js

Important verification note:
The contact form currently validates the required fields and prepares an email draft using `mailto:`. It does not transmit or store submissions. A real hosted form endpoint/business inbox must be configured before advertising it as a working submission form.

Deployment:
Create a Render Static Site connected to the Git repository containing these files.
Build command: (leave empty if allowed; otherwise `echo "Static site"`)
Publish directory: `.`

The original Wix site should remain untouched as the backup.
