# Inventário técnico da revisão 0007

[Voltar à auditoria da Fase 0](auth-mail-baseline.md) · 27/12/2026

## PostgreSQL

Realizei a leitura dos catálogos de `ia/ia`, `ia-validation/ia` e `ia-validation/ia_test`. Coincidiram as relações, a nulabilidade por coluna, as definições das restrições e os índices independentes listados. Este recorte não compara todos os tipos, defaults ou privilégios. Alembic também conferiu os modelos contra bancos de validação. Nenhum valor de coluna integra o inventário.

A consulta usou `pg_class`, `pg_attribute`, `pg_constraint`, `pg_index`, `pg_get_constraintdef` e `pg_get_indexdef` no esquema public. Das 182 restrições, 122 são NOT NULL e 60 são chaves ou verificações. Há 41 índices adicionais, inclusive três únicos parciais. Em particular, excluir uma conta por cascata não é uma operação disponível. A aplicação precisa tratar os vínculos RESTRICT antes da remoção.

| Tabela | NOT NULL | Colunas opcionais |
| --- | --- | --- |
| `account_emails` | account_id, address, comparison_key, verified_at | — |
| `account_profiles` | account_id, full_name, locale, time_zone, version, updated_at | display_name |
| `accounts` | username, password_hash, admin, preferences, id, created_at, status, security_version, preferences_version, password_policy | password_changed_at |
| `alembic_version` | version_num | — |
| `audit` | target, event, owner, id, created_at | — |
| `conversations` | title, updated_at, owner, id, created_at | project_id, previous, thread, container, pinned_at, archived_at, removed_at |
| `external_identities` | account_id, provider, issuer, subject, id, created_at | last_used_at |
| `identity_challenges` | purpose, destination, address, token_digest, expires_at, id, created_at | account_id, security_version, parent_id, csrf_digest, consumed_at, revoked_at, completion_key |
| `legal_acceptances` | account_id, kind, version, document_digest, action, id, created_at | — |
| `mail_outbox` | address, purpose, state, attempts, expires_at, id, created_at | account_id, parent_id, security_version, claimed_at, failure |
| `memory_items` | key, text, id, created_at, owner, origin, version, updated_at | conversation_id, project_id |
| `messages` | conversation_id, role, text, details, id, created_at | run_id |
| `projects` | title, owner, id, created_at | — |
| `resources` | kind, remote, name, mime, size, deleting, owner, id, created_at, saved | conversation_id, parent, expires_at, digest, project_id, remote_expires_at |
| `runs` | request_id, model, status, input_tokens, output_tokens, cached_tokens, owner, id, created_at, provider | conversation_id, estimated_microusd, finished_at |
| `sessions` | digest, csrf, expires_at, calls, owner, id, created_at, security_version, method | last_seen_at, authenticated_at, reauth_until, reauth_purpose, client_label |
| `summaries` | id, created_at, conversation_id, first_id, last_id, last_at, version, text, updated_at | — |
| `tasks` | kind, state, payload, attempts, available_at, owner, id, created_at | project_id, result, lease, failure |

### Restrições e índices por tabela

Os trechos são saídas de catálogo para consulta. O grupo inicial de cada bloco contém as restrições. Os índices que já sustentam PK ou UNIQUE não aparecem novamente.

#### account_emails

```sql
FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT
UNIQUE (comparison_key)
PRIMARY KEY (account_id)
```

#### account_profiles

```sql
FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (account_id)
```

#### accounts

```sql
PRIMARY KEY (id)
UNIQUE (username)
CHECK (((password_policy)::text = ANY ((ARRAY['legacy'::character varying, 'nfc'::character varying])::text[])))
CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'disabled'::character varying])::text[])))
```

#### alembic_version

```sql
PRIMARY KEY (version_num)
```

#### audit

```sql
FOREIGN KEY (owner) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (id)

CREATE INDEX ix_audit_owner ON public.audit USING btree (owner)
CREATE INDEX ix_audit_target ON public.audit USING btree (target)
```

#### conversations

```sql
FOREIGN KEY (owner) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (id)
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT

CREATE INDEX ix_conversations_owner ON public.conversations USING btree (owner)
CREATE INDEX ix_conversations_portuguese ON public.conversations USING gin (to_tsvector('portuguese'::regconfig, (title)::text))
CREATE INDEX ix_conversations_project_id ON public.conversations USING btree (project_id)
CREATE INDEX ix_conversations_removed_at ON public.conversations USING btree (removed_at)
CREATE INDEX ix_conversations_simple ON public.conversations USING gin (to_tsvector('simple'::regconfig, (title)::text))
CREATE INDEX ix_conversations_updated_at ON public.conversations USING btree (updated_at)
CREATE INDEX ix_project_recent ON public.conversations USING btree (owner, project_id, updated_at DESC, id DESC)
CREATE INDEX ix_recent ON public.conversations USING btree (owner, archived_at, updated_at DESC, id DESC)
```

#### external_identities

```sql
FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT
UNIQUE (account_id, provider)
UNIQUE (issuer, subject)
PRIMARY KEY (id)

CREATE INDEX ix_external_identities_account_id ON public.external_identities USING btree (account_id)
```

#### identity_challenges

```sql
FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (id)
UNIQUE (token_digest)

CREATE INDEX ix_challenge_destination ON public.identity_challenges USING btree (destination, purpose)
CREATE INDEX ix_identity_challenges_account_id ON public.identity_challenges USING btree (account_id)
CREATE INDEX ix_identity_challenges_expires_at ON public.identity_challenges USING btree (expires_at)
```

#### legal_acceptances

```sql
FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT
UNIQUE (account_id, kind, version, action)
PRIMARY KEY (id)
```

#### mail_outbox

```sql
FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (id)

CREATE INDEX ix_mail_outbox_account_id ON public.mail_outbox USING btree (account_id)
CREATE INDEX ix_mail_outbox_state ON public.mail_outbox USING btree (state)
```

#### memory_items

```sql
FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
UNIQUE (conversation_id, key)
FOREIGN KEY (owner) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (id)
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
CHECK (((conversation_id IS NULL) OR (project_id IS NULL)))

CREATE INDEX ix_memory_items_owner ON public.memory_items USING btree (owner)
CREATE INDEX ix_memory_items_portuguese ON public.memory_items USING gin (to_tsvector('portuguese'::regconfig, (text)::text))
CREATE INDEX ix_memory_items_simple ON public.memory_items USING gin (to_tsvector('simple'::regconfig, (text)::text))
CREATE UNIQUE INDEX uq_memory_global ON public.memory_items USING btree (owner, key) WHERE ((project_id IS NULL) AND (conversation_id IS NULL))
CREATE UNIQUE INDEX uq_memory_project ON public.memory_items USING btree (project_id, key) WHERE (project_id IS NOT NULL)
```

#### messages

```sql
FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
PRIMARY KEY (id)
CHECK (((role)::text = ANY ((ARRAY['user'::character varying, 'assistant'::character varying])::text[])))
FOREIGN KEY (run_id) REFERENCES runs(id) ON DELETE SET NULL

CREATE INDEX ix_history ON public.messages USING btree (conversation_id, created_at, id)
CREATE INDEX ix_messages_portuguese ON public.messages USING gin (to_tsvector('portuguese'::regconfig, (text)::text))
CREATE INDEX ix_messages_run_id ON public.messages USING btree (run_id)
CREATE INDEX ix_messages_simple ON public.messages USING gin (to_tsvector('simple'::regconfig, (text)::text))
```

#### projects

```sql
FOREIGN KEY (owner) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (id)

CREATE INDEX ix_projects_owner ON public.projects USING btree (owner)
```

#### resources

```sql
FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE RESTRICT
FOREIGN KEY (owner) REFERENCES accounts(id) ON DELETE RESTRICT
UNIQUE (owner, remote, kind)
PRIMARY KEY (id)
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
CHECK ((size >= 0))

CREATE INDEX ix_resources_conversation_id ON public.resources USING btree (conversation_id)
CREATE INDEX ix_resources_digest ON public.resources USING btree (digest)
CREATE INDEX ix_resources_expires_at ON public.resources USING btree (expires_at)
CREATE INDEX ix_resources_owner ON public.resources USING btree (owner)
CREATE INDEX ix_resources_project_id ON public.resources USING btree (project_id)
```

#### runs

```sql
CHECK (((input_tokens >= 0) AND (output_tokens >= 0) AND (cached_tokens >= 0)))
FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE SET NULL
FOREIGN KEY (owner) REFERENCES accounts(id) ON DELETE RESTRICT
UNIQUE (owner, request_id)
PRIMARY KEY (id)

CREATE INDEX ix_runs_conversation_id ON public.runs USING btree (conversation_id)
CREATE INDEX ix_runs_owner ON public.runs USING btree (owner)
CREATE INDEX ix_runs_status ON public.runs USING btree (status, created_at)
CREATE UNIQUE INDEX uq_running_conversation ON public.runs USING btree (conversation_id) WHERE ((status)::text = 'running'::text)
```

#### sessions

```sql
UNIQUE (digest)
FOREIGN KEY (owner) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (id)

CREATE INDEX ix_session_owner_expiry ON public.sessions USING btree (owner, expires_at)
CREATE INDEX ix_sessions_expires_at ON public.sessions USING btree (expires_at)
CREATE INDEX ix_sessions_owner ON public.sessions USING btree (owner)
```

#### summaries

```sql
FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
UNIQUE (conversation_id)
PRIMARY KEY (id)
```

#### tasks

```sql
FOREIGN KEY (owner) REFERENCES accounts(id) ON DELETE RESTRICT
PRIMARY KEY (id)
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
CHECK (((state)::text = ANY ((ARRAY['pending'::character varying, 'queued'::character varying, 'running'::character varying, 'cancelled'::character varying, 'failed'::character varying, 'done'::character varying])::text[])))

CREATE INDEX ix_task_queue ON public.tasks USING btree (state, available_at)
CREATE INDEX ix_tasks_owner ON public.tasks USING btree (owner)
CREATE INDEX ix_tasks_project_id ON public.tasks USING btree (project_id)
```

## API do checkout

O método `app.openapi()` gerou 73 operações em 57 caminhos. Há 24 operações de identidade em `/auth` e `/me` sob o prefixo da API. A tabela registra o schema JSON nomeado de entrada e o primeiro status de resposta documentado. Um traço indica ausência de referência direta a modelo JSON, como em multipart, arrays, respostas sem corpo ou respostas dinâmicas. Leia os parâmetros, a autorização e as regras de estado no [mapa funcional](auth-mail-baseline.md#rotas-e-telas).

O OpenAPI lista 200 no callback OIDC. A implementação devolve 303 para uma rota local nos retornos tratados. A leitura HEAD de `/health/live` e os caminhos da SPA estão fora do OpenAPI. Na Fase 1, alinhar status, modelos de resposta e schemas Zod, inclusive erros e resultados sem corpo.

| Método | Caminho | Entrada | Status | Saída |
| --- | --- | --- | --- | --- |
| GET | `/api/v1/admin/metrics` | - | 200 | - |
| GET | `/api/v1/admin/policies/eval` | - | 200 | - |
| POST | `/api/v1/admin/policies/feedback` | PolicyFeedbackBody | 200 | - |
| POST | `/api/v1/admin/policies/preview` | PolicyPreviewBody | 200 | - |
| POST | `/api/v1/auth/challenges/exchange` | Proof | 200 | - |
| POST | `/api/v1/auth/login` | Login | 200 | Identity |
| POST | `/api/v1/auth/oidc/complete` | - | 200 | Identity |
| GET | `/api/v1/auth/oidc/{name}/callback` | - | 200 | - |
| POST | `/api/v1/auth/oidc/{name}/start` | Start | 200 | - |
| GET | `/api/v1/auth/options` | - | 200 | - |
| POST | `/api/v1/auth/password/forgot` | Destination | 202 | - |
| POST | `/api/v1/auth/password/reset` | NewPassword | 204 | - |
| POST | `/api/v1/auth/reauthenticate` | Reauth | 200 | Identity |
| POST | `/api/v1/auth/registration/complete` | Registration | 201 | - |
| POST | `/api/v1/auth/registration/start` | Destination | 202 | - |
| GET | `/api/v1/auth/session` | - | 200 | Identity |
| DELETE | `/api/v1/auth/session` | - | 204 | - |
| POST | `/api/v1/auth/verification/resend` | Destination | 202 | - |
| GET | `/api/v1/capabilities` | - | 200 | - |
| GET | `/api/v1/containers` | - | 200 | - |
| POST | `/api/v1/containers` | Title | 201 | FileView |
| GET | `/api/v1/containers/{key}` | - | 200 | FileView |
| DELETE | `/api/v1/containers/{key}` | - | 202 | - |
| POST | `/api/v1/containers/{key}/files/{file_id}` | - | 201 | FileView |
| POST | `/api/v1/containers/{key}/sync` | - | 200 | - |
| GET | `/api/v1/conversations` | - | 200 | - |
| POST | `/api/v1/conversations` | NewConversation | 201 | Item |
| POST | `/api/v1/conversations/responses` | FirstTurn | 200 | - |
| GET | `/api/v1/conversations/{id}` | - | 200 | ChatView |
| PATCH | `/api/v1/conversations/{id}` | EditChat | 200 | ChatView |
| DELETE | `/api/v1/conversations/{id}` | - | 204 | - |
| GET | `/api/v1/conversations/{id}/memory` | - | 200 | - |
| PUT | `/api/v1/conversations/{id}/memory/{key}` | Note | 200 | Note |
| DELETE | `/api/v1/conversations/{id}/memory/{key}` | - | 204 | - |
| GET | `/api/v1/conversations/{id}/messages` | - | 200 | - |
| POST | `/api/v1/conversations/{id}/responses` | Turn | 200 | - |
| POST | `/api/v1/files` | - | 201 | FileView |
| GET | `/api/v1/files` | - | 200 | - |
| GET | `/api/v1/files/storage/usage` | - | 200 | - |
| GET | `/api/v1/files/{id}` | - | 200 | FileView |
| DELETE | `/api/v1/files/{id}` | - | 202 | - |
| GET | `/api/v1/files/{id}/content` | - | 200 | - |
| POST | `/api/v1/files/{id}/keep` | Keep | 201 | FileView |
| GET | `/api/v1/me` | - | 200 | - |
| PATCH | `/api/v1/me` | EditProfile | 200 | - |
| POST | `/api/v1/me/email/complete` | Confirm | 204 | - |
| POST | `/api/v1/me/email/start` | Change | 202 | - |
| GET | `/api/v1/me/identities` | - | 200 | - |
| DELETE | `/api/v1/me/identities/{id}` | - | 204 | - |
| POST | `/api/v1/me/password` | ChangePassword | 200 | Identity |
| GET | `/api/v1/me/sessions` | - | 200 | - |
| DELETE | `/api/v1/me/sessions` | - | 204 | - |
| DELETE | `/api/v1/me/sessions/{id}` | - | 204 | - |
| GET | `/api/v1/memory` | - | 200 | - |
| GET | `/api/v1/memory/entries` | - | 200 | - |
| PUT | `/api/v1/memory/{key}` | Note | 200 | Note |
| DELETE | `/api/v1/memory/{key}` | - | 204 | - |
| GET | `/api/v1/projects` | - | 200 | - |
| POST | `/api/v1/projects` | Title | 201 | Item |
| DELETE | `/api/v1/projects/{id}` | - | 204 | - |
| GET | `/api/v1/projects/{id}` | - | 200 | Item |
| GET | `/api/v1/runs` | - | 200 | - |
| GET | `/api/v1/runs/{request_id}` | - | 200 | - |
| GET | `/api/v1/settings` | - | 200 | Preferences |
| PUT | `/api/v1/settings` | Preferences | 200 | Preferences |
| POST | `/api/v1/tasks` | TaskInput | 201 | - |
| GET | `/api/v1/tasks` | - | 200 | - |
| GET | `/api/v1/tasks/maintenance` | - | 200 | - |
| POST | `/api/v1/tasks/maintenance/{id}/retry` | - | 200 | - |
| PATCH | `/api/v1/tasks/{id}` | TaskAction | 200 | - |
| GET | `/api/v1/tasks/{id}/events` | - | 200 | - |
| GET | `/health/live` | - | 200 | - |
| GET | `/health/ready` | - | 200 | - |
