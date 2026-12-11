
-- name: brand
SELECT brand, COUNT(*) n, 100.0*AVG((loyalty>=9)-(loyalty<=6)) loyalty, AVG(csat) csat,
 100.0*AVG(loyalty>=9) promoters, 100.0*AVG(loyalty BETWEEN 7 AND 8) passives, 100.0*AVG(loyalty<=6) detractors
FROM f GROUP BY brand ORDER BY loyalty DESC;

-- name: region
SELECT region, brand, COUNT(*) n, 100.0*AVG((loyalty>=9)-(loyalty<=6)) loyalty, AVG(csat) csat FROM f GROUP BY region, brand;

-- name: monthly
SELECT substr(survey_date,1,7) month, brand, 100.0*AVG((loyalty>=9)-(loyalty<=6)) loyalty FROM f GROUP BY 1,2 ORDER BY 1;

-- name: touchpoint
SELECT brand, AVG(onboarding) onboarding, AVG(product) product, AVG(digital_app) digital_app, AVG(billing) billing, AVG(support) support FROM f GROUP BY brand;
