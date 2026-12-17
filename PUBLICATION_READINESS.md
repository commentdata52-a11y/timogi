# Eitaa publication readiness — Timoji

Source: https://developer.eitaa.com/docs/PublishingRequirements/
Supporting official docs: https://github.com/eitaa/Documentation/blob/main/docs/Develop/AuthorizationViaHash.md and https://github.com/eitaa/Documentation/blob/main/docs/Develop/SendMassage.md

- Authentication: signed Init Data verified on the backend, time-limited, no phone/contact login, no demo login route. Signed session bearer held in memory.
- Welcome: one delivery attempt per verified Eitaa account with signed write permission; persistent delivery record; ambiguous sends are not blindly retried. Actual delivery depends on permission, Eitaa API availability and quota. Review failed/unknown statuses before any manual retry.
- Back navigation: SDK BackButton and browser history, hide on home; restore the previous internal route; direct reaction launch remains compact.
- SDK: official remote script in head; theme, ready and back callbacks guarded. Responsive layouts and safe areas; actual Android, Windows and Web client tests are required before application submission.
- No sales or payment feature exists. Public emoji gallery is free. E-commerce trust mark, payment gateway and 100% checkout coupon are not implemented because no checkout exists; confirm applicability with Eitaa reviewers. Do not represent a fake purchase as a working discount flow.
- Privacy: in-app data-use and support information, no contact request, public aggregate counts, ownership not inferred from links. Public emoji packs are moderated and can be reported.
- Final publication, legal terms acceptance, festival requirements, platform testing, welcome delivery and reviewer decision remain owner/reviewer tasks. Native message reaction counts are not edited by this app.
