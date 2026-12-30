# hdtp-spec — the specification's gates, its whitepaper build, and publishing that build.
#
# Publishing is local and the maintainer's; no CI holds a credential. The PDF and its meta go into
# the private bucket hdtp-private, which hdtp.io serves to registered readers.
# CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID come from the file ENV_FILE names (../.env by
# default), loaded into the recipe's shell only.

SHELL := /bin/bash
.DEFAULT_GOAL := help
ROOT     := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
ENV_FILE ?= $(abspath $(ROOT)/../.env)
# Each target first says, by name, what this machine lacks for it.
need      = @node scripts/needs.mjs $(1)
# A draft is laid out without the IETF outline, so without Python and Pandoc.
RENDER    = modules chrome $(if $(filter draft%,$(VERSION)),,python3 pandoc)
WITH_ENV  = set -a && . "$(ENV_FILE)" && set +a &&

.PHONY: help check build spec-html ietf ietf-check formats publish hooks

help:
	@awk 'BEGIN{FS=":.*## "} /^[a-zA-Z_-]+:.*## /{printf "  \033[1m%-9s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

check: ## the vectors, the references and the schema's reference and examples, the web renderer, open fonts only, the schema held to hdtp-identity's contract, and the publish recipe against a stub wrangler
	$(call need,modules identity kit chrome python3 pandoc)
	npm run vectors:check
	npm run docs:check
	npm run spec:check
	npm run schema:check
	npm run publish:check

build: ## render the newest released version into dist/hdtp-whitepaper.pdf and its meta (the build is also a gate)
	$(call need,$(RENDER))
	npm run build -- --ref "$(REF)" $(if $(VERSION),--version "$(VERSION)")

# The web fragments the protocol site vendors: one committed version of the specification (VERSION
# at REF, never the working tree) rendered into OUT, which must be gitignored here or outside this
# repository. VERSION defaults to the newest released version at REF.
REF ?= HEAD
OUT ?= dist/spec
spec-html: ## render VERSION (default: the newest released) at REF (default HEAD) into OUT (default dist/spec)
	$(call need,$(RENDER))
	npm run spec:html -- --ref $(REF) --out $(OUT) $(if $(VERSION),--version $(VERSION))

# Same committed specification as spec-html; RFCXML is an artifact, not another source.
IETF_OUT ?= dist/ietf
ietf: ## compile RFCXML from VERSION (default: newest released directory) at REF
	$(call need,python3 pandoc)
	python3 ietf/build.py --ref "$(REF)" --out "$(IETF_OUT)" $(if $(VERSION),--version "$(VERSION)")

ietf-check: ## compile RFCXML, verify reproducibility and source attribution, then render it to text and HTML
	$(call need,python3 pandoc xml2rfc)
	@$(MAKE) -s ietf
	python3 ietf/build.py --check --ref "$(REF)" --out "$(IETF_OUT)" $(if $(VERSION),--version "$(VERSION)")

formats: ## build PDF, web HTML and RFCXML from one committed source
	$(call need,$(RENDER) xml2rfc)
	@ref=$$(git rev-parse --verify --end-of-options "$(REF)^{commit}") && \
	  $(MAKE) -s build spec-html ietf-check REF="$$ref"

hooks: ## point git at githooks/: pre-push runs make check, commit-msg refuses a local machine path
	git config core.hooksPath githooks

publish: check build ## build, then put the PDF and its meta into the private bucket, together
	@test -f "$(ENV_FILE)" || { echo "no .env at $(ENV_FILE)"; exit 1; }
	node -e "const fs=require('fs');const m=JSON.parse(fs.readFileSync('dist/hdtp-whitepaper.meta.json','utf8'));const b=fs.statSync('dist/hdtp-whitepaper.pdf').size;if(m.bytes!==b){console.error('the meta says '+m.bytes+' bytes, the PDF is '+b+': not one build, nothing published');process.exit(1)}console.log('publishing '+m.version+' ('+b+' bytes)')"
	$(WITH_ENV) npm run publish
