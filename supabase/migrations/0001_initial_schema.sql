-- 0001_initial_schema.sql
-- Core Supabase PostgreSQL schema and Row Level Security (RLS) policies for Caresaar.
-- All timestamps are stored in UTC (TIMESTAMPTZ).

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- 1. Patients
CREATE TABLE IF NOT EXISTS public.patients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_user_id UUID NOT NULL,
    display_name TEXT NOT NULL CHECK (char_length(trim(display_name)) > 0),
    preferred_language TEXT NOT NULL DEFAULT 'en' CHECK (preferred_language IN ('hi', 'en')),
    timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata' CHECK (char_length(trim(timezone)) > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_patients_owner_user_id ON public.patients(owner_user_id);

CREATE TRIGGER trg_patients_updated_at
    BEFORE UPDATE ON public.patients
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 2. Caregivers
CREATE TABLE IF NOT EXISTS public.caregivers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES public.patients(id) ON DELETE CASCADE,
    caregiver_user_id UUID,
    display_name TEXT NOT NULL CHECK (char_length(trim(display_name)) > 0),
    phone_e164 TEXT NOT NULL CHECK (phone_e164 ~ '^\+[1-9][0-9]{6,14}$'),
    is_primary BOOLEAN NOT NULL DEFAULT TRUE,
    whatsapp_opt_in_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_caregivers_patient_id ON public.caregivers(patient_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_caregivers_one_primary_per_patient
    ON public.caregivers(patient_id) WHERE is_primary = TRUE;

CREATE TRIGGER trg_caregivers_updated_at
    BEFORE UPDATE ON public.caregivers
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3. Consultations
CREATE TABLE IF NOT EXISTS public.consultations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES public.patients(id) ON DELETE CASCADE,
    recording_storage_key TEXT,
    transcript_text TEXT,
    detected_language TEXT,
    transcription_status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (transcription_status IN ('PENDING', 'PROCESSING', 'SUCCEEDED', 'FAILED', 'UNAVAILABLE')),
    recorded_at TIMESTAMPTZ,
    retention_delete_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_consultations_patient_id ON public.consultations(patient_id);

CREATE TRIGGER trg_consultations_updated_at
    BEFORE UPDATE ON public.consultations
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 4. Prescriptions
CREATE TABLE IF NOT EXISTS public.prescriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES public.patients(id) ON DELETE CASCADE,
    consultation_id UUID NOT NULL REFERENCES public.consultations(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'DRAFT'
        CHECK (status IN ('DRAFT', 'NEEDS_REVIEW', 'CONFIRMED', 'REJECTED', 'SUPERSEDED')),
    confirmed_by UUID,
    confirmed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_prescriptions_patient_id ON public.prescriptions(patient_id);
CREATE INDEX IF NOT EXISTS idx_prescriptions_consultation_id ON public.prescriptions(consultation_id);

CREATE TRIGGER trg_prescriptions_updated_at
    BEFORE UPDATE ON public.prescriptions
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 5. Medications (extracted candidates + human-reviewed records)
CREATE TABLE IF NOT EXISTS public.medications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES public.patients(id) ON DELETE CASCADE,
    prescription_id UUID NOT NULL REFERENCES public.prescriptions(id) ON DELETE CASCADE,
    name TEXT NOT NULL CHECK (char_length(trim(name)) > 0),
    brand_name TEXT,
    generic_name TEXT,
    strength TEXT,
    formulation TEXT,
    dose_instruction TEXT,
    image_url TEXT,
    image_source TEXT,
    image_match_status TEXT NOT NULL DEFAULT 'UNAVAILABLE'
        CHECK (image_match_status IN ('VERIFIED_TEXT_MATCH', 'CANDIDATE', 'UNAVAILABLE', 'DEMO')),
    source_quote TEXT NOT NULL DEFAULT '',
    extraction_confidence NUMERIC CHECK (extraction_confidence IS NULL OR (extraction_confidence >= 0 AND extraction_confidence <= 1)),
    review_status TEXT NOT NULL DEFAULT 'NEEDS_REVIEW'
        CHECK (review_status IN ('NEEDS_REVIEW', 'CONFIRMED', 'REJECTED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_medications_patient_id ON public.medications(patient_id);
CREATE INDEX IF NOT EXISTS idx_medications_prescription_id ON public.medications(prescription_id);

CREATE TRIGGER trg_medications_updated_at
    BEFORE UPDATE ON public.medications
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 6. Medication Schedules (only created/activated for confirmed prescriptions)
CREATE TABLE IF NOT EXISTS public.medication_schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    medication_id UUID NOT NULL REFERENCES public.medications(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES public.patients(id) ON DELETE CASCADE,
    frequency TEXT NOT NULL,
    local_times JSONB NOT NULL DEFAULT '[]'::jsonb,
    food_instruction TEXT,
    start_date DATE,
    end_date DATE,
    timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    confirmed_at TIMESTAMPTZ,
    schedule_version INTEGER NOT NULL DEFAULT 1 CHECK (schedule_version >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_medication_schedules_patient_active
    ON public.medication_schedules(patient_id, is_active);

CREATE TRIGGER trg_medication_schedules_updated_at
    BEFORE UPDATE ON public.medication_schedules
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 7. Reminder Events
CREATE TABLE IF NOT EXISTS public.reminder_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES public.patients(id) ON DELETE CASCADE,
    schedule_id UUID NOT NULL REFERENCES public.medication_schedules(id) ON DELETE CASCADE,
    scheduled_at_utc TIMESTAMPTZ NOT NULL,
    scheduled_local_time TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'ACKNOWLEDGED', 'SNOOZED', 'UNCONFIRMED', 'CANCELLED')),
    acknowledged_at TIMESTAMPTZ,
    snoozed_until TIMESTAMPTZ,
    unconfirmed_at TIMESTAMPTZ,
    escalation_status TEXT NOT NULL DEFAULT 'NONE'
        CHECK (escalation_status IN ('NONE', 'ELIGIBLE', 'SUBMITTED', 'SENT', 'DELIVERED', 'FAILED')),
    idempotency_key TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_reminder_events_patient_scheduled
    ON public.reminder_events(patient_id, scheduled_at_utc);

CREATE TRIGGER trg_reminder_events_updated_at
    BEFORE UPDATE ON public.reminder_events
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 8. Notification Attempts
CREATE TABLE IF NOT EXISTS public.notification_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reminder_event_id UUID NOT NULL REFERENCES public.reminder_events(id) ON DELETE CASCADE,
    channel TEXT NOT NULL DEFAULT 'whatsapp' CHECK (channel IN ('whatsapp')),
    provider_message_id TEXT,
    request_status TEXT NOT NULL CHECK (request_status IN ('PENDING', 'ACCEPTED', 'FAILED')),
    delivery_status TEXT CHECK (delivery_status IS NULL OR delivery_status IN ('sent', 'delivered', 'read', 'failed')),
    attempted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    error_code TEXT,
    idempotency_key TEXT NOT NULL UNIQUE
);

CREATE INDEX IF NOT EXISTS idx_notification_attempts_event_id
    ON public.notification_attempts(reminder_event_id);

-- 9. Audit Events (no raw audio or full transcripts stored here)
CREATE TABLE IF NOT EXISTS public.audit_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id UUID NOT NULL REFERENCES public.patients(id) ON DELETE CASCADE,
    actor_id UUID,
    entity_type TEXT NOT NULL,
    entity_id UUID NOT NULL,
    action TEXT NOT NULL,
    before_data JSONB,
    after_data JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_events_patient_created
    ON public.audit_events(patient_id, created_at DESC);

-- Authorization helper for Row Level Security
CREATE OR REPLACE FUNCTION public.user_can_access_patient(target_patient_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.patients p
        WHERE p.id = target_patient_id
          AND p.owner_user_id = auth.uid()
    )
    OR EXISTS (
        SELECT 1
        FROM public.caregivers c
        WHERE c.patient_id = target_patient_id
          AND c.caregiver_user_id = auth.uid()
    );
$$;

-- Enable RLS across all tables
ALTER TABLE public.patients ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.caregivers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.consultations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.prescriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.medications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.medication_schedules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reminder_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notification_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_events ENABLE ROW LEVEL SECURITY;

-- Policies
CREATE POLICY patients_select_policy ON public.patients
    FOR SELECT USING (public.user_can_access_patient(id));
CREATE POLICY patients_insert_policy ON public.patients
    FOR INSERT WITH CHECK (owner_user_id = auth.uid());
CREATE POLICY patients_update_policy ON public.patients
    FOR UPDATE USING (public.user_can_access_patient(id))
    WITH CHECK (public.user_can_access_patient(id));

CREATE POLICY caregivers_policy ON public.caregivers
    FOR ALL USING (public.user_can_access_patient(patient_id))
    WITH CHECK (public.user_can_access_patient(patient_id));

CREATE POLICY consultations_policy ON public.consultations
    FOR ALL USING (public.user_can_access_patient(patient_id))
    WITH CHECK (public.user_can_access_patient(patient_id));

CREATE POLICY prescriptions_policy ON public.prescriptions
    FOR ALL USING (public.user_can_access_patient(patient_id))
    WITH CHECK (public.user_can_access_patient(patient_id));

CREATE POLICY medications_policy ON public.medications
    FOR ALL USING (public.user_can_access_patient(patient_id))
    WITH CHECK (public.user_can_access_patient(patient_id));

CREATE POLICY medication_schedules_policy ON public.medication_schedules
    FOR ALL USING (public.user_can_access_patient(patient_id))
    WITH CHECK (public.user_can_access_patient(patient_id));

CREATE POLICY reminder_events_policy ON public.reminder_events
    FOR ALL USING (public.user_can_access_patient(patient_id))
    WITH CHECK (public.user_can_access_patient(patient_id));

CREATE POLICY notification_attempts_select_policy ON public.notification_attempts
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.reminder_events re
            WHERE re.id = notification_attempts.reminder_event_id
              AND public.user_can_access_patient(re.patient_id)
        )
    );

CREATE POLICY audit_events_select_policy ON public.audit_events
    FOR SELECT USING (public.user_can_access_patient(patient_id));
