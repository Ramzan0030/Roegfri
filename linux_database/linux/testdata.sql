-- Testdata: esp32_2 er set for 20 minutter siden (OK)
INSERT INTO enhed_status (enhed, board, sidst_set) VALUES
    ('esp32_2', 'esp32_2', now() - interval '20 minutes')
ON CONFLICT (enhed) DO UPDATE SET sidst_set = EXCLUDED.sidst_set;

-- Test af advarsel: sæt esp32_2 til at være set for 2 dage siden
-- UPDATE enhed_status SET sidst_set = now() - interval '2 days' WHERE enhed = 'esp32_2';
