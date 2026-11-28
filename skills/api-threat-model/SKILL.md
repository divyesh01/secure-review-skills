---
name: api-threat-model
description: Passively examine local codebases to discover API endpoints, caller trust tiers, credential contexts, and authorization safeguards, producing an evidence-linked attack surface register.
license: MIT
---

# API Threat Surface Static Modeler

## Purpose
Guide an automated agent through a strictly non-invasive, source-code-only analysis of an application's Application Programming Interface (API) attack surface. This workflow extracts entry points, maps identity propagation, audits authorization boundaries, and highlights access control gaps without executing code, generating network traffic, or mutating repository files.

## Defensive Guardrails & Operating Boundaries
To preserve system safety and audit integrity, adhere strictly to these constraints:
- **Static Analysis Only**: Inspect source files, framework configurations, and schema definitions directly from disk. Do not run application code, launch local servers, trigger unit tests, or initiate network connections.
- **No Exploitation or Fuzzing**: Never formulate exploit payloads, verify vulnerabilities against running instances, or simulate threat-actor probing.
- **Zero File Modifications**: Perform read-only evaluation. Do not refactor, patch, format, or alter repository contents.
- **Redaction of Discovered Secrets**: When API tokens, private keys, database credentials, or test passwords appear in code or fixtures, never output them in plain text. Replace with `[REDACTED]` or cite only the source file and line coordinates.
- **Evidence Chain Verification**: Never treat the absence of a control in an incomplete single-file view (such as an isolated handler missing inline checks while routing or middleware reside elsewhere) as proof that an endpoint is unprotected. Trace controls across route registrations, middleware cascades, handler logic, and data-access layers before drawing conclusions. If the entire relevant end-to-end chain is present and traced in a single self-contained file, `UNPROTECTED` can be used; the warning is against drawing conclusions from an incomplete single-file view.

---

## Step-by-Step Discovery Procedure

### 1. Ingress & Route Inventory
Locate all ingress vectors where external data enters the application within the designated inspection scope:
- Explicitly record inspected directories, file paths, and framework entry points.
- Identify router configurations, framework controller decorators, route registration modules, and schema manifests (e.g., Express/Fastify route trees, Django URL patterns, Spring controller mappings, ASP.NET routing attributes, FastAPI endpoints, GraphQL resolver maps, gRPC `.proto` contracts).
- Catalog associated transport methods (HTTP verbs, RPC procedures, GraphQL mutations/queries).
- Record wildcard matches, fallback handlers, and hidden administrative or diagnostic paths discovered in scope.
- Treat endpoint counts as bounded strictly to discovered routes in the inspected scope, rather than exhaustive system-wide inventories.

### 2. Caller Context & Boundary Traversal
Evaluate where requests originate and determine their trust tier:
- Classify incoming caller profiles: anonymous public users, authenticated standard users, administrative operators, internal microservices, scheduled worker jobs, or third-party webhooks.
- Examine boundary assumptions: reverse-proxy headers (such as `X-Forwarded-*`), TLS client certificate verification, VPC-internal isolation flags, or CORS definitions.
- Determine whether caller trust is established at an external gateway layer or verified locally within the service.

### 3. Authentication Context Tracing
Map how client identity is established and attached to the execution thread:
- Trace global interceptors, route-level middleware, authentication filters, or decorator guards.
- Note supported credential types: session cookies, Bearer JWTs, mutual TLS, static API headers, or signed HMAC signatures.
- Highlight authentication bypass paths (e.g., login handlers, public health probes, open documentation endpoints, webhook receivers).
- Detect unverified header dependencies where caller identity claims are accepted without cryptographic signature or token verification.

### 4. Authorization & Evidence Chain Tracing
Assess whether authenticated entities are constrained to appropriate actions and objects across the full request lifecycle:
- Trace the end-to-end evidence chain across relevant route registration, middleware pipelines, handler functions, data-access constraints (e.g., tenant or owner query filters), and callers where available.
- Never treat a missing control in an incomplete single-file view (such as a handler lacking inline checks when middleware or persistence logic lives in uninspected files) as proof that an endpoint is unprotected; controls may be enforced upstream in middleware/gateways or downstream in data-access layers. However, when the entire relevant end-to-end chain is present and traced within a single file, `UNPROTECTED` can be used.
- Check for policy enforcement patterns: Role-Based Access Control (RBAC), Attribute-Based Access Control (ABAC), permission bitmasks, or custom tenancy filters.
- Audit object-level entitlement: verify whether data access queries enforce tenant or owner constraints derived from the verified session, rather than trusting client-provided entity IDs in the URL path or payload body.

### 5. Sensitive Object & Transaction Cataloging
Document critical assets exposed through each discovered route:
- Flag operations exposing Personally Identifiable Information (PII), payment attributes, authentication credentials, cryptographic keys, or system configuration.
- Mark high-impact state transitions: account deletion, balance mutation, privilege escalation, batch export, bulk update, or raw command invocation.

### 6. Unknowns, Scope Bounds & Ambiguity Tagging
Deterministically flag control paths where the evidence chain is incomplete:
- If an evidence chain is incomplete or controls may live outside inspected files (e.g., upstream reverse proxies, external gateways, uninspected middleware, runtime configuration), classify the control state as `UNKNOWN` or `UNVERIFIED` and state the missing evidence.
- Reserve confirmed security finding labels (such as `UNPROTECTED`) strictly for supported end-to-end chains where lack of control is proven across all layers within the inspected scope.
- Never assume an unreferenced route is secure or non-routable without verifiable repository evidence.

---

## Deliverable Format & Output Template

Present the completed static analysis in the following structured layout:

### 1. Attack Surface Scope & Bounded Metrics
- **Inspected Scope**: Explicit list of inspected directories, configuration files, and framework entry points.
- **Discovered Route Endpoints**: Count of mapped handler endpoints discovered within the inspected scope.
- **Scope Completeness Boundary**: Explicit statement that endpoint counts cover only discovered routes in the inspected scope, not the whole system.
- **Exposure Breakdown**: Public / Unauthenticated count; Authenticated count; Routes with Unverified or Unknown controls count; Confirmed unprotected count.

### 2. Route-to-Evidence Matrix (Template)

*(Output template: replace placeholder row with discovered routes. Do not include fictional evidence or speculative findings.)*

| Route & Method | Caller / Ingress Boundary | Auth Mechanism | Target Entity / Action | Authorization Safeguard | Evidence Coordinates | Verification Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `[METHOD /path/placeholder]` | `[Caller trust tier]` | `[Auth mechanism / middleware]` | `[Entity / action]` | `[Enforced checks across chain]` | `[file:line coordinates]` | `[VERIFIED / UNVERIFIED / UNKNOWN / UNPROTECTED]` |

#### Status Legend
- `VERIFIED`: Complete end-to-end evidence chain (registration, middleware, handler, data-access constraints) traced and confirmed in local source.
- `UNKNOWN` / `UNVERIFIED`: Evidence chain is incomplete, uninspected, or controls may reside outside inspected files (e.g., upstream reverse proxy, runtime flags, external gateway). The specific missing evidence must be stated.
- `UNPROTECTED`: Confirmed security finding reserved strictly for endpoints where an end-to-end chain was traced across registration, middleware, handler, and data-access layers within the inspected scope, and demonstrably lacks authentication or authorization safeguards. `UNPROTECTED` can be used when the entire relevant end-to-end chain is present and traced in one file; the warning is against drawing conclusions from an incomplete single-file view.

### 3. Critical Exposure Observations
- Enumerate confirmed security findings supported by a complete, verified end-to-end evidence chain.
- Document endpoints with incomplete evidence chains (`UNKNOWN` / `UNVERIFIED`), stating the missing evidence, uninspected files, or upstream dependencies requiring further review.
- Highlight structural risks (e.g., client-controlled tenancy identifiers, direct object references without owner validation) while noting whether enforcement could occur in uninspected layers.
