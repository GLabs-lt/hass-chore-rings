# Built card bundle

`npm run build` in `frontend-src/` writes `chore-rings-cards.js` here. It is
not committed: the release workflow builds it and attaches `chore_rings.zip`
to each GitHub release, which is what HACS installs (D-010). The integration
serves the bundle and loads it on every dashboard, so users don't add a
Lovelace resource by hand.
