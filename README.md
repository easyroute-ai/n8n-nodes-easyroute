# n8n-nodes-easyroute

**EasyRoute — AI models at better prices.** [Pricing](https://easyroute.space/en/pricing)

Standard PAYG example, no subscription (2026-12-28, USD per 1M tokens): DeepSeek V4.1 Flash — $0.158349 input / $0.633398 output. [Current pricing](https://easyroute.space/en/pricing).


An EasyRoute community node for [n8n](https://n8n.io/). EasyRoute provides an OpenAI-compatible API gateway for multiple AI model providers through one API key. This package talks only to EasyRoute's public API, not directly to those providers. The source is public on GitHub, but the package is not yet published on npm or verified by n8n and does not imply any partnership with n8n or model vendors.

## Installation

After publication, install `n8n-nodes-easyroute` using the [community node installation instructions](https://docs.n8n.io/integrations/community-nodes/installation/). Until then, build and test locally using the instructions below. Requires n8n 2.50 or later (tested locally with 2.50.20); Node.js 24+ is needed for development.

## Credentials

1. Open [EasyRoute](https://easyroute.space/go/github_n8n_node) and create a dedicated API key. Set the model and spending limits appropriate for your workflow.
2. In n8n, create an **EasyRoute API** credential and paste the key in the **API Key** field. Do not include the word `Bearer`; the node adds it. Never put the key in an exported workflow or a text parameter.
3. The credential check calls `GET https://api.easyroute.space/v1/models`; no model inference is needed.

The node's HTTPS host is fixed to `api.easyroute.space`; redirects are disabled. The credential is stored by n8n rather than by this package.

## Operations

| Resource | Operation | Endpoint | Output |
| --- | --- | --- | --- |
| Model | Get Many | GET `/v1/models` | One output item per model in the response `data` array |
| Chat Completion | Create | POST `/v1/chat/completions` | The full non-streaming response, including `choices`, actual `model` and `usage` when the API returns them |

Chat Completion requires a model ID (look it up with Model → Get Many or the [catalog](https://easyroute.space/en/models)), a user message, optional system message, and a max completion token cap (default 256). The selected model must support Chat Completions. The returned model ID can differ due to server-side routing; check it if exact model selection matters. A model ID check is not independent proof of provenance.

**Running Chat Completion consumes your metered EasyRoute balance.** The token cap is not a total-cost guarantee, and input tokens, upstream retry behavior, model-specific limits and any workflow retries may affect the amount charged. See [pricing](https://easyroute.space/en/pricing). Use synthetic data in the first test and review AI-generated content before acting on it. API requests are sent to EasyRoute and may be routed by the service to model providers; configure credentials, access and data handling appropriately. This version supports only the operations listed above; streaming, embeddings, images, video, audio and agent chat-model subnodes are not implemented.

### Example workflow

Import `examples/easyroute-chat.n8n.json` from the package or source repository once this node is installed. It is inactive, contains a fictional prompt, and does not contain credentials. Select your own EasyRoute API credential on the two EasyRoute nodes. Test Model → Get Many first, then enable the disabled Chat Completion node and explicitly run it when you are ready to incur usage charges. The example has no message-send or automated action node.

## Development

This project was generated with the official `n8n-node` CLI using the declarative custom template. Install with `npm ci`, then:

```sh
npm run lint
npm run build
npm test
npm pack --dry-run
```

Run `npm run dev` to test in a separate local n8n instance; it uses Docker or Podman. Never point the development environment at a production n8n database.

For end-to-end tests without real credentials or API charges, use the optional test script with an installed local n8n CLI:

```sh
python3 tests/test_n8n_mock.py /absolute/path/to/n8n
```

The script loads a disposable copy of the compiled node and changes only the two fixed base URL literals in that copy to a loopback mock server. It imports dummy credentials and workflows into an isolated n8n data directory and runs the actual n8n Server CLI. It never sends the requests to EasyRoute. These tests validate integration behavior, not live API availability or quality.

## Release and verification (maintainer only)

The included GitHub Actions workflow is based on n8n's official scaffold and publishes only a deliberately pushed version tag, with npm provenance. Before enabling publication, create the matching public repository, review the package metadata and lockfile, verify the npm name again, and configure the npm trusted publisher for GitHub Actions (`publish.yml`). For first publication of a name that does not exist yet, configure the permitted narrowly scoped granular npm token in the repository secrets if necessary; do not store tokens in source. No release has been made. Never run the release command or push a release tag until the owner has authorized publication. Once published, an authorized EasyRoute representative may submit for review in the [n8n Creator Portal](https://creators.n8n.io/nodes). Approval is not guaranteed; n8n may decline aggregation/proxy-layer nodes under its verification guidelines.

- [EasyRoute API documentation](https://easyroute.space/en/docs)
- [n8n community node standards](https://docs.n8n.io/connect/create-nodes/deploy-your-node/submit-community-nodes)
- [n8n verification guidelines](https://docs.n8n.io/connect/create-nodes/build-your-node/reference/verification-guidelines)

## License

MIT for the original source code. The EasyRoute logo and brand mark remain the property of EasyRoute and are not licensed under MIT.
