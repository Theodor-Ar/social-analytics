CREATE INDEX idx_communities_company_id ON communities (company_id);
CREATE INDEX idx_ad_campaigns_company_id ON ad_campaigns (company_id);
CREATE INDEX idx_posts_community_id ON posts (community_id);
CREATE INDEX idx_posts_published_at ON posts (published_at);
CREATE INDEX idx_posts_campaign_id ON posts (campaign_id) WHERE campaign_id IS NOT NULL;
CREATE INDEX idx_post_topics_topic_id ON post_topics (topic_id);
CREATE INDEX idx_metric_snapshots_response_id ON metric_snapshots (response_id);
CREATE INDEX idx_api_responses_payload_gin ON api_responses USING GIN (raw_payload);