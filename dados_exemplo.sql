-- Dados de exemplo idempotentes para o Gerenciador de Eventos da Semana Acadêmica
-- Cenários incluídos:
--   1) Evento com capacidade 1 (lotado: 1 inscrição)
--   2) Evento com capacidade 4 (com vagas: 2 inscrições, restam 2 vagas)
--   3) Evento com capacidade 8 (sem inscrições: 0 inscrições)

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    speaker TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0 AND capacity <= 10000),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS registrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER NOT NULL,
    participant_name TEXT NOT NULL,
    participant_email TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    UNIQUE (event_id, participant_email)
);

CREATE INDEX IF NOT EXISTS idx_registrations_event_id
ON registrations (event_id);

-- 1) Evento capacidade 1 — lotado
INSERT INTO events (title, speaker, capacity, created_at)
SELECT
    'Mentoria Individual de Carreira em Engenharia de Software',
    'Profa. Dra. Beatriz Almeida',
    1,
    '2026-05-12T09:00:00+00:00'
WHERE NOT EXISTS (
    SELECT 1
    FROM events
    WHERE title = 'Mentoria Individual de Carreira em Engenharia de Software'
);

-- 2) Evento capacidade 4 — com vagas disponíveis
INSERT INTO events (title, speaker, capacity, created_at)
SELECT
    'Laboratório de Bancos de Dados com SQLite',
    'Prof. Me. Ricardo Santos',
    4,
    '2026-05-12T14:00:00+00:00'
WHERE NOT EXISTS (
    SELECT 1
    FROM events
    WHERE title = 'Laboratório de Bancos de Dados com SQLite'
);

-- 3) Evento capacidade 8 — sem inscrições
INSERT INTO events (title, speaker, capacity, created_at)
SELECT
    'Roda de Conversa: Inteligência Artificial na Graduação',
    'Dr. Eduardo Nogueira',
    8,
    '2026-05-12T18:00:00+00:00'
WHERE NOT EXISTS (
    SELECT 1
    FROM events
    WHERE title = 'Roda de Conversa: Inteligência Artificial na Graduação'
);

-- Inscrição 1/1 no evento lotado (capacidade 1)
INSERT INTO registrations (event_id, participant_name, participant_email, created_at)
SELECT
    e.id,
    'Ana Paula Ferreira',
    'ana.ferreira@semana.edu.br',
    '2026-05-12T09:30:00+00:00'
FROM events AS e
WHERE e.title = 'Mentoria Individual de Carreira em Engenharia de Software'
  AND NOT EXISTS (
      SELECT 1
      FROM registrations AS r
      WHERE r.event_id = e.id
        AND r.participant_email = 'ana.ferreira@semana.edu.br'
  );

-- Inscrições 2/4 no evento com vagas (capacidade 4)
INSERT INTO registrations (event_id, participant_name, participant_email, created_at)
SELECT
    e.id,
    'Bruno Costa Lima',
    'bruno.lima@semana.edu.br',
    '2026-05-12T14:15:00+00:00'
FROM events AS e
WHERE e.title = 'Laboratório de Bancos de Dados com SQLite'
  AND NOT EXISTS (
      SELECT 1
      FROM registrations AS r
      WHERE r.event_id = e.id
        AND r.participant_email = 'bruno.lima@semana.edu.br'
  );

INSERT INTO registrations (event_id, participant_name, participant_email, created_at)
SELECT
    e.id,
    'Camila Rocha Mendes',
    'camila.mendes@semana.edu.br',
    '2026-05-12T14:20:00+00:00'
FROM events AS e
WHERE e.title = 'Laboratório de Bancos de Dados com SQLite'
  AND NOT EXISTS (
      SELECT 1
      FROM registrations AS r
      WHERE r.event_id = e.id
        AND r.participant_email = 'camila.mendes@semana.edu.br'
  );

COMMIT;
