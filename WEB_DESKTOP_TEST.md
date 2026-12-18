# Web and desktop client verification
The same HTTPS service supports the official Eitaa WebApp SDK on all clients. Layout adapts to the actual mini-app viewport: floating navigation on narrow windows; sidebar on widths >= 960px. Direct reaction links retain a compact layout. Do not bypass signed initData for a plain browser.

Manual release checklist (requires a real signed-in Eitaa account on each client):
- Eitaa Web https://web.eitaa.com/ and current native desktop client https://eitaa.com/desktop/.
- Open https://eitaa.com/timoji_app/timojireact inside Eitaa. Confirm signed login and first-use screen. Resize window and check keyboard focus, theme and navigation.
- Create a reaction from a public message URL; open its official glass-button link; select/remove a reaction and verify counts.
- Open channels, check saved settings and permitted publisher connection; do not send a test message to a live channel without explicit authorization.
- Verify profile, stats, CSV/XLSX export, and native back/close. Confirm global font if administrator has already uploaded it.
- Browser-only public address is https://timoji.onrender.com/; it intentionally requires Eitaa login and is not a standalone authentication service.
Official Eitaa desktop WebView inspection instructions: https://github.com/eitaa/Documentation/blob/main/docs/TestAndDebug.md
