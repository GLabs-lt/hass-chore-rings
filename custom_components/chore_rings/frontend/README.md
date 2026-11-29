# Built card bundle

`npm run build` in `frontend-src/` writes `chore-rings-cards.js` here. It is
committed so HACS installs include the cards; CI fails if it is out of date
with the source. The integration serves it and loads it on every dashboard,
so users don't add a Lovelace resource by hand.
