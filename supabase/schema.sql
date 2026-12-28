-- InterVue AI — Supabase PostgreSQL Schema & RLS Policies
-- Run this script in your Supabase Dashboard -> SQL Editor.

-- Enable UUID extension (usually already enabled on Supabase)
create extension if not exists "pgcrypto";

-- =============================================================================
-- 1. PROFILES
-- =============================================================================
create table if not exists public.profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    display_name text not null default '',
    created_at timestamptz not null default now()
);

alter table public.profiles enable row level security;

drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own" on public.profiles
    for select using (auth.uid() = id);

drop policy if exists "profiles_insert_own" on public.profiles;
create policy "profiles_insert_own" on public.profiles
    for insert with check (auth.uid() = id);

drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own" on public.profiles
    for update using (auth.uid() = id) with check (auth.uid() = id);

-- Auto-create profile row when a new auth user signs up
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = public
as $$
begin
    insert into public.profiles (id, display_name)
    values (
        new.id,
        coalesce(new.raw_user_meta_data ->> 'display_name', split_part(new.email, '@', 1))
    )
    on conflict (id) do nothing;
    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
    after insert on auth.users
    for each row execute procedure public.handle_new_user();

-- =============================================================================
-- 2. RESUMES
-- =============================================================================
create table if not exists public.resumes (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    file_name text not null,
    file_type text not null check (file_type in ('pdf', 'docx')),
    storage_path text not null default '',
    extracted_text text not null default '',
    extracted_data jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists idx_resumes_user_id on public.resumes(user_id);

alter table public.resumes enable row level security;

drop policy if exists "resumes_select_own" on public.resumes;
create policy "resumes_select_own" on public.resumes
    for select using (auth.uid() = user_id);

drop policy if exists "resumes_insert_own" on public.resumes;
create policy "resumes_insert_own" on public.resumes
    for insert with check (auth.uid() = user_id);

drop policy if exists "resumes_update_own" on public.resumes;
create policy "resumes_update_own" on public.resumes
    for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "resumes_delete_own" on public.resumes;
create policy "resumes_delete_own" on public.resumes
    for delete using (auth.uid() = user_id);

-- =============================================================================
-- 3. JOB DESCRIPTIONS
-- =============================================================================
create table if not exists public.job_descriptions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    job_title text not null,
    description_text text not null,
    analysis_data jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists idx_job_descriptions_user_id on public.job_descriptions(user_id);

alter table public.job_descriptions enable row level security;

drop policy if exists "jd_select_own" on public.job_descriptions;
create policy "jd_select_own" on public.job_descriptions
    for select using (auth.uid() = user_id);

drop policy if exists "jd_insert_own" on public.job_descriptions;
create policy "jd_insert_own" on public.job_descriptions
    for insert with check (auth.uid() = user_id);

drop policy if exists "jd_update_own" on public.job_descriptions;
create policy "jd_update_own" on public.job_descriptions
    for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "jd_delete_own" on public.job_descriptions;
create policy "jd_delete_own" on public.job_descriptions
    for delete using (auth.uid() = user_id);

-- =============================================================================
-- 4. INTERVIEW SESSIONS
-- =============================================================================
create table if not exists public.interview_sessions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    resume_id uuid references public.resumes(id) on delete set null,
    job_description_id uuid references public.job_descriptions(id) on delete set null,
    candidate_name text not null,
    job_title text not null,
    status text not null default 'created' check (
        status in ('created', 'preparing', 'ready', 'in_progress', 'completed', 'cancelled', 'failed')
    ),
    question_limit integer not null default 18,
    current_question_index integer not null default 0,
    followup_count integer not null default 0,
    provider_session_id text,
    provider_embed_url text,
    provider_conversation_id text,
    metadata jsonb not null default '{}'::jsonb,
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz not null default now()
);

create index if not exists idx_interview_sessions_user_id on public.interview_sessions(user_id);
create index if not exists idx_interview_sessions_status on public.interview_sessions(status);

alter table public.interview_sessions enable row level security;

drop policy if exists "sessions_select_own" on public.interview_sessions;
create policy "sessions_select_own" on public.interview_sessions
    for select using (auth.uid() = user_id);

drop policy if exists "sessions_insert_own" on public.interview_sessions;
create policy "sessions_insert_own" on public.interview_sessions
    for insert with check (auth.uid() = user_id);

drop policy if exists "sessions_update_own" on public.interview_sessions;
create policy "sessions_update_own" on public.interview_sessions
    for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "sessions_delete_own" on public.interview_sessions;
create policy "sessions_delete_own" on public.interview_sessions
    for delete using (auth.uid() = user_id);

-- =============================================================================
-- 5. INTERVIEW QUESTIONS
-- =============================================================================
create table if not exists public.interview_questions (
    id uuid primary key default gen_random_uuid(),
    interview_id uuid not null references public.interview_sessions(id) on delete cascade,
    question_order integer not null,
    question_text text not null,
    category text not null,
    difficulty text not null default 'medium',
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    unique (interview_id, question_order)
);

create index if not exists idx_interview_questions_interview_id on public.interview_questions(interview_id);

alter table public.interview_questions enable row level security;

drop policy if exists "questions_select_own" on public.interview_questions;
create policy "questions_select_own" on public.interview_questions
    for select using (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_questions.interview_id and s.user_id = auth.uid()
        )
    );

drop policy if exists "questions_insert_own" on public.interview_questions;
create policy "questions_insert_own" on public.interview_questions
    for insert with check (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_questions.interview_id and s.user_id = auth.uid()
        )
    );

drop policy if exists "questions_delete_own" on public.interview_questions;
create policy "questions_delete_own" on public.interview_questions
    for delete using (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_questions.interview_id and s.user_id = auth.uid()
        )
    );

-- =============================================================================
-- 6. INTERVIEW ANSWERS
-- =============================================================================
create table if not exists public.interview_answers (
    id uuid primary key default gen_random_uuid(),
    interview_id uuid not null references public.interview_sessions(id) on delete cascade,
    question_id uuid not null references public.interview_questions(id) on delete cascade,
    transcript_text text not null,
    created_at timestamptz not null default now(),
    -- Prevent duplicate answer submissions for the same question
    unique (interview_id, question_id)
);

create index if not exists idx_interview_answers_interview_id on public.interview_answers(interview_id);

alter table public.interview_answers enable row level security;

drop policy if exists "answers_select_own" on public.interview_answers;
create policy "answers_select_own" on public.interview_answers
    for select using (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_answers.interview_id and s.user_id = auth.uid()
        )
    );

drop policy if exists "answers_insert_own" on public.interview_answers;
create policy "answers_insert_own" on public.interview_answers
    for insert with check (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_answers.interview_id and s.user_id = auth.uid()
        )
    );

drop policy if exists "answers_delete_own" on public.interview_answers;
create policy "answers_delete_own" on public.interview_answers
    for delete using (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_answers.interview_id and s.user_id = auth.uid()
        )
    );

-- =============================================================================
-- 7. INTERVIEW REPORTS
-- =============================================================================
create table if not exists public.interview_reports (
    id uuid primary key default gen_random_uuid(),
    interview_id uuid not null unique references public.interview_sessions(id) on delete cascade,
    overall_score numeric,
    grade text not null default 'N/A',
    category_scores jsonb not null default '{}'::jsonb,
    strengths jsonb not null default '[]'::jsonb,
    improvements jsonb not null default '[]'::jsonb,
    recommendations jsonb not null default '[]'::jsonb,
    question_feedback jsonb not null default '[]'::jsonb,
    resume_jd_summary jsonb not null default '{}'::jsonb,
    limitations jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists idx_interview_reports_interview_id on public.interview_reports(interview_id);

alter table public.interview_reports enable row level security;

drop policy if exists "reports_select_own" on public.interview_reports;
create policy "reports_select_own" on public.interview_reports
    for select using (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_reports.interview_id and s.user_id = auth.uid()
        )
    );

drop policy if exists "reports_insert_own" on public.interview_reports;
create policy "reports_insert_own" on public.interview_reports
    for insert with check (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_reports.interview_id and s.user_id = auth.uid()
        )
    );

drop policy if exists "reports_delete_own" on public.interview_reports;
create policy "reports_delete_own" on public.interview_reports
    for delete using (
        exists (
            select 1 from public.interview_sessions s
            where s.id = interview_reports.interview_id and s.user_id = auth.uid()
        )
    );

-- =============================================================================
-- 8. PRIVATE STORAGE BUCKET FOR RESUMES
-- =============================================================================
-- Create private bucket named 'resumes' in Supabase Storage:
insert into storage.buckets (id, name, public)
values ('resumes', 'resumes', false)
on conflict (id) do nothing;

drop policy if exists "resumes_storage_select_own" on storage.objects;
create policy "resumes_storage_select_own" on storage.objects
    for select using (
        bucket_id = 'resumes'
        and auth.uid()::text = (storage.foldername(name))[1]
    );

drop policy if exists "resumes_storage_insert_own" on storage.objects;
create policy "resumes_storage_insert_own" on storage.objects
    for insert with check (
        bucket_id = 'resumes'
        and auth.uid()::text = (storage.foldername(name))[1]
    );

drop policy if exists "resumes_storage_delete_own" on storage.objects;
create policy "resumes_storage_delete_own" on storage.objects
    for delete using (
        bucket_id = 'resumes'
        and auth.uid()::text = (storage.foldername(name))[1]
    );

-- Note: HR / Manager Demo data is completely isolated in code and never stored in
-- candidate tables. Demo users cannot access any row in the tables above.
