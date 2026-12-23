# London Property Services — Render static site

Four-page static website migrated from Wix to Render.

## Pages and assets
- `index.html` — Home, How It Works and FAQs
- `about.html` — About Us
- `services.html` — Services
- `contact.html` — Quote enquiry form
- `styles.css` — Site styling
- `contact.js` — Shared navigation and footer-year behaviour

## Contact form
The Contact page currently embeds a HubSpot form using the HubSpot EU1 embed script and portal/form identifiers in `contact.html`.

The older `mailto:` form handler is no longer the active Contact page form. The embedded form's live submission, HubSpot contact creation, notification routing and consent settings must be tested in the browser and in the connected HubSpot account before the form is described as fully verified.

## Deployment
- Hosting: Render Static Site
- Repository: `versus09/London-Property-Services-`
- Branch: `main`
- Publish directory: `.`
- Build command: none

The original Wix site should remain untouched as a backup.
