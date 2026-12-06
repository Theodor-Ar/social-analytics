CREATE ROLE analytics_admin WITH LOGIN PASSWORD 'strong_admin_password';
CREATE ROLE etl_loader WITH LOGIN PASSWORD 'strong_etl_password';
CREATE ROLE bi_reader WITH LOGIN PASSWORD 'strong_bi_password';

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

GRANT ALL PRIVILEGES ON SCHEMA public TO analytics_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO analytics_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO analytics_admin;

GRANT USAGE ON SCHEMA public TO etl_loader, bi_reader;

GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO etl_loader;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO etl_loader;

GRANT SELECT ON
    platforms,
    companies,
    communities,
    ad_campaigns,
    posts,
    topics,
    post_topics,
    metric_snapshots
TO bi_reader;