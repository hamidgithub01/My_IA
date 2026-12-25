CREATE TABLE daily_tracking_status (
    Date DATE NOT NULL,
    Section_Key VARCHAR(50) NOT NULL,
    Review_Status VARCHAR(30) NOT NULL DEFAULT 'NOT_STARTED',

    Created_At TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    Updated_At TIMESTAMP NOT NULL
        DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (Date, Section_Key),

    INDEX idx_tracking_section_date (
        Section_Key,
        Date
    ),

    CONSTRAINT chk_tracking_review_status
        CHECK (
            Review_Status IN (
                'NOT_STARTED',
                'IN_PROGRESS',
                'REVIEWED',
                'CONFIRMED_NONE',
                'NOT_REQUIRED'
            )
        )
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;
