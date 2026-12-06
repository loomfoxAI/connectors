# Loomfox connectors

The list of connectors that Loomfox offers when you set up a company or a worker.
A connector is an MCP server that gives workers access to a tool such as GitHub,
Stripe or Figma.

Each connector is one folder under `connectors/`:

```
connectors/stripe/
  connector.toml   # what it is and how to reach its MCP server
  logo.svg         # one-colour brand mark, 24×24 viewBox
```

CI checks every pull request with `scripts/validate.py` and builds
`dist/index.json` with `scripts/build_index.py`. Loomfox ships a copy of that
index, so the list works offline.

Want to add one? See [CONTRIBUTING.md](CONTRIBUTING.md).

## Trust

A connector lets an agent act in someone's account, and a `[server.local]`
entry runs a program on their Mac. So:

- Every pull request is reviewed by a maintainer before it merges.
- Local servers must pin an exact version. `latest` and ranges are rejected.
- Logos may only contain plain SVG shapes: no scripts, links or styles.
- New entries from the community are marked `status = "community"`.
  Maintainers change it to `verified` after checking the server's source.

## Logos

Logos come from [Simple Icons](https://simpleicons.org) (CC0). Brand names
and logos belong to their owners and are used only to identify the service.

## License

MIT for the code and data in this repository.
