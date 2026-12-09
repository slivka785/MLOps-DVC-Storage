CREATE TABLE IF NOT EXISTS predictions (
 id BIGSERIAL PRIMARY KEY,
 message_id TEXT NOT NULL,
 message_text TEXT NOT NULL,
 predicted_class TEXT NOT NULL CHECK (predicted_class IN ('phishing','legitimate')),
 phishing_probability DOUBLE PRECISION NOT NULL CHECK (phishing_probability >= 0 AND phishing_probability <= 1),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_predictions_created_at ON predictions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_class ON predictions(predicted_class);
