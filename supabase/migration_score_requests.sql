-- ═══════════════════════════════════════════════════════════════════════════
-- JDrum PWA · PDF 원클릭 자동 채보 요청 큐 — public.score_requests 확장
--   · 대상: Supabase 프로젝트 Jdrum (nsmyphrgrxmpgsedvwvm)
--   · 기존 JDrum-admin 채보 요청 큐(public.score_requests)에 PWA 익명 접수용
--     컬럼(video_id · channel · source · requested_at)과 RPC(jd_submit_score_request)를 더한다.
--   · 보안(RLS)
--       - anon: 테이블 SELECT/UPDATE/DELETE 불가. INSERT는 지정 열만 가능하고
--         RLS WITH CHECK로 status='pending' · source='jdrum_pwa' ·
--         youtube_url='https://youtu.be/'||video_id · 길이 제한을 강제한다.
--       - authenticated: SELECT/UPDATE/DELETE는 owner(jd_is_owner())만.
--       - INSERT는 anon·authenticated 모두 가능(RPC jd_submit_score_request 또는 위 조건의 직접 INSERT).
--       - 중복 대기 방지: video_id 부분 유니크 인덱스(status='pending' AND video_id<>'').
--         RPC는 중복이면 already_queued를 친절히 반환한다.
--   · 여러 번 실행해도 안전(idempotent). Supabase 대시보드 → SQL Editor → 전체 붙여넣기 → Run
-- ═══════════════════════════════════════════════════════════════════════════

-- 0) 새 프로젝트에 이 파일만 실행하는 경우를 위해 JDrum-admin 스키마와 같은 모양으로 먼저 만든다.
--    (이미 있으면 아무 일도 하지 않는다)
create extension if not exists pgcrypto;

create table if not exists public.score_requests (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  artist text not null default '',
  youtube_url text not null default '',
  requester_id uuid default auth.uid(),
  requester_name text not null default '',
  requester_type text not null default '개인' check (requester_type in ('레슨회원', '개인', '협력사')),
  priority text not null default 'normal' check (priority in ('high', 'normal')),
  status text not null default 'pending',
  note text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 1) PWA 원클릭 접수용 컬럼
alter table public.score_requests add column if not exists video_id text not null default '';
alter table public.score_requests add column if not exists channel text not null default '';
-- 기존 JDrum-admin 화면이 넣는 요청은 source를 지정하지 않으므로 기본값은 jdrum_admin,
-- PWA 접수(RPC)는 source='jdrum_pwa'를 명시적으로 넣는다.
alter table public.score_requests add column if not exists source text not null default 'jdrum_admin';
alter table public.score_requests add column if not exists requested_at timestamptz not null default now();

-- 새 접수의 기본 상태는 pending (JDrum-admin 화면은 status='waiting'을 명시적으로 넣는다)
alter table public.score_requests alter column status set default 'pending';

-- 기존 행에 video_id가 비어 있으면 youtube_url에서 추출해 채운다
update public.score_requests
   set video_id = substring(youtube_url from '(?:youtu\.be/|[?&]v=)([A-Za-z0-9_-]{11})')
 where video_id = ''
   and youtube_url ~ '(youtu\.be/|[?&]v=)';

-- 2) 상태 · 길이 · 형식 제약
--    기존: waiting / in_progress / done  →  PWA: pending / rejected 를 더한다
alter table public.score_requests drop constraint if exists score_requests_status_check;
alter table public.score_requests
  add constraint score_requests_status_check
  check (status in ('pending', 'waiting', 'in_progress', 'done', 'rejected'));

alter table public.score_requests drop constraint if exists score_requests_text_len_check;
alter table public.score_requests
  add constraint score_requests_text_len_check
  check (
    char_length(title) between 1 and 200
    and char_length(artist) <= 200
    and char_length(channel) <= 120
    and char_length(youtube_url) <= 200
    and char_length(note) <= 500
    and char_length(video_id) <= 20
    and char_length(source) <= 40
  );

alter table public.score_requests drop constraint if exists score_requests_video_id_check;
alter table public.score_requests
  add constraint score_requests_video_id_check
  check (video_id = '' or video_id ~ '^[A-Za-z0-9_-]{11}$');

-- 3) 인덱스 — 대기 중 같은 영상(video_id) 중복 접수 금지 + 큐 조회용
create unique index if not exists uq_score_requests_pending_video
  on public.score_requests (video_id)
  where status = 'pending' and video_id <> '';

create index if not exists idx_score_requests_requested
  on public.score_requests (status, requested_at);

-- 4) 원클릭 접수 RPC (Security Definer)
--    anon·authenticated 모두 실행 가능. 입력을 검증·정제하고 pending으로 한 건만 넣는다.
--    반환 예:
--      {"ok": true, "status": "queued",         "request_id": "<uuid>"}
--      {"ok": true, "status": "already_queued", "request_id": "<uuid>"}
--      {"ok": false,"status": "invalid" | "rate_limited" | "queue_full", "message": "..."}
create or replace function public.jd_submit_score_request(
  p_video_id text,
  p_title text default '',
  p_channel text default '',
  p_note text default ''
) returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_vid text := btrim(coalesce(p_video_id, ''));
  v_title text := left(btrim(regexp_replace(coalesce(p_title, ''), '[[:space:]]+', ' ', 'g')), 200);
  v_channel text := left(btrim(regexp_replace(coalesce(p_channel, ''), '[[:space:]]+', ' ', 'g')), 120);
  v_note text := left(btrim(coalesce(p_note, '')), 500);
  v_id uuid;
  v_status text;
  v_recent integer;
  v_pending integer;
begin
  if v_vid !~ '^[A-Za-z0-9_-]{11}$' then
    return jsonb_build_object('ok', false, 'status', 'invalid', 'message', '유튜브 영상 ID가 올바르지 않아요.');
  end if;
  if v_title = '' then
    return jsonb_build_object('ok', false, 'status', 'invalid', 'message', '곡 제목이 비어 있어요.');
  end if;

  -- 이미 대기열에 있는 영상이면 새로 넣지 않고 알려 준다
  select id, status into v_id, v_status
    from public.score_requests
   where video_id = v_vid
     and status in ('pending', 'waiting')
   order by requested_at asc
   limit 1;
  if v_id is not null then
    return jsonb_build_object('ok', true, 'status', 'already_queued', 'request_id', v_id, 'queue_status', v_status);
  end if;

  -- 익명 접수 남용 방지: 최근 1분 PWA 접수 30건 · 대기 300건 상한
  select count(*) into v_recent
    from public.score_requests
   where source = 'jdrum_pwa' and requested_at > now() - interval '1 minute';
  if v_recent >= 30 then
    return jsonb_build_object('ok', false, 'status', 'rate_limited', 'message', '요청이 잠시 몰렸어요. 1분 뒤에 다시 시도해 주세요.');
  end if;

  select count(*) into v_pending
    from public.score_requests
   where status in ('pending', 'waiting');
  if v_pending >= 300 then
    return jsonb_build_object('ok', false, 'status', 'queue_full', 'message', '대기열이 가득 찼어요. 잠시 후 다시 시도해 주세요.');
  end if;

  begin
    insert into public.score_requests
      (video_id, title, artist, channel, youtube_url, note, status, source, requester_type, priority, requested_at)
    values
      (v_vid, v_title, v_channel, v_channel, 'https://youtu.be/' || v_vid, v_note, 'pending', 'jdrum_pwa', '개인', 'normal', now())
    returning id into v_id;
  exception when unique_violation then
    select id into v_id
      from public.score_requests
     where video_id = v_vid and status = 'pending'
     limit 1;
    return jsonb_build_object('ok', true, 'status', 'already_queued', 'request_id', v_id);
  end;

  return jsonb_build_object('ok', true, 'status', 'queued', 'request_id', v_id);
end;
$$;

revoke all on function public.jd_submit_score_request(text, text, text, text) from public;
grant execute on function public.jd_submit_score_request(text, text, text, text) to anon, authenticated;

comment on function public.jd_submit_score_request(text, text, text, text) is
  'JDrum PWA 공개 웹앱의 PDF 채보 원클릭 요청을 score_requests(pending)에 접수한다.';

-- 5) RLS — 공개(anon)는 INSERT만 · 조회·수정·삭제는 owner만
alter table public.score_requests enable row level security;

drop policy if exists sr_select on public.score_requests;
create policy sr_select on public.score_requests for select to authenticated
  using (public.jd_is_owner());

drop policy if exists sr_update on public.score_requests;
create policy sr_update on public.score_requests for update to authenticated
  using (public.jd_is_owner()) with check (public.jd_is_owner());

drop policy if exists sr_delete on public.score_requests;
create policy sr_delete on public.score_requests for delete to authenticated
  using (public.jd_is_owner());

-- JDrum-admin(로그인한 관리자)이 화면에서 요청을 등록하는 기존 경로
drop policy if exists sr_insert on public.score_requests;
create policy sr_insert on public.score_requests for insert to authenticated
  with check (public.jd_current_role() is not null);

-- 공개 접수 경로: 값 제한을 모두 통과하는 행만 INSERT 허용
drop policy if exists sr_public_insert on public.score_requests;
create policy sr_public_insert on public.score_requests for insert to anon, authenticated
  with check (
    status = 'pending'
    and source = 'jdrum_pwa'
    and video_id ~ '^[A-Za-z0-9_-]{11}$'
    and youtube_url = 'https://youtu.be/' || video_id
    and char_length(title) between 1 and 200
    and char_length(channel) <= 120
    and char_length(note) <= 500
    and requester_id is null
    and priority = 'normal'
    and requester_type = '개인'
  );

-- 6) 테이블 권한 — anon은 INSERT(지정 열)만. 조회·수정·삭제 권한 없음
revoke all on public.score_requests from anon;
grant insert (video_id, title, artist, channel, youtube_url, note, status, source, requester_type, priority)
  on public.score_requests to anon;

-- authenticated: 기존 JDrum-admin 권한 유지(행 단위 접근은 위 RLS가 owner로 제한)
grant usage on schema public to authenticated;
grant select, insert, update, delete on public.score_requests to authenticated;

-- 7) PostgREST 스키마 캐시 새로고침 (새 RPC·컬럼 즉시 반영)
notify pgrst, 'reload schema';
