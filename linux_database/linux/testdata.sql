INSERT INTO enhed_status (enhed, board, sidst_set) VALUES
    ('ir_sensor',       'esp32_1', now() - interval '10 minutes'),
    ('steppermotor',    'esp32_1', now() - interval '10 minutes'),
    ('magnetkontakt',   'esp32_2', now() - interval '20 minutes'),
    ('vibrationsmotor', 'esp32_2', now() - interval '2 days')
ON CONFLICT (enhed) DO UPDATE SET sidst_set = EXCLUDED.sidst_set;
