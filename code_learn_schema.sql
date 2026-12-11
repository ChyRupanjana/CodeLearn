-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Dec 11, 2026 at 02:38 AM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `code_learn`
--

-- --------------------------------------------------------

--
-- Table structure for table `admin_config`
--

CREATE TABLE `admin_config` (
  `id` tinyint(4) NOT NULL,
  `salt` char(32) NOT NULL,
  `password_hash` char(64) NOT NULL
) ;

-- --------------------------------------------------------

--
-- Table structure for table `app_session`
--

CREATE TABLE `app_session` (
  `id` tinyint(4) NOT NULL,
  `logged_in_user` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL,
  `saved_at` datetime(6) DEFAULT NULL
) ;

-- --------------------------------------------------------

--
-- Table structure for table `contest`
--

CREATE TABLE `contest` (
  `contest_id` varchar(40) NOT NULL,
  `module_id` varchar(10) NOT NULL,
  `unlock_after_lessons` int(11) NOT NULL DEFAULT 0,
  `title_en` varchar(150) NOT NULL,
  `title_bn` varchar(150) NOT NULL,
  `app_link` varchar(120) GENERATED ALWAYS AS (concat('codelearn://contest/',`contest_id`)) VIRTUAL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `leaderboard`
--

CREATE TABLE `leaderboard` (
  `leaderboard_id` int(11) NOT NULL,
  `contest_id` varchar(40) NOT NULL,
  `username` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `rank_no` int(11) NOT NULL DEFAULT 0,
  `problems_solved` int(11) NOT NULL DEFAULT 0,
  `penalty_minutes` int(11) NOT NULL DEFAULT 0,
  `updated_at` datetime(6) NOT NULL DEFAULT current_timestamp(6) ON UPDATE current_timestamp(6)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `lesson`
--

CREATE TABLE `lesson` (
  `lesson_id` int(11) NOT NULL,
  `module_id` varchar(10) NOT NULL,
  `title_en` varchar(150) NOT NULL,
  `title_bn` varchar(150) NOT NULL,
  `content_en` text NOT NULL,
  `content_bn` text NOT NULL,
  `code_example` text DEFAULT NULL,
  `language` varchar(10) NOT NULL,
  `app_link` varchar(120) GENERATED ALWAYS AS (concat('codelearn://lesson/',`lesson_id`)) VIRTUAL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `module`
--

CREATE TABLE `module` (
  `module_id` varchar(10) NOT NULL,
  `name_en` varchar(20) NOT NULL,
  `name_bn` varchar(20) NOT NULL,
  `app_link` varchar(120) GENERATED ALWAYS AS (concat('codelearn://module/',`module_id`)) VIRTUAL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `problem`
--

CREATE TABLE `problem` (
  `problem_id` varchar(40) NOT NULL,
  `contest_id` varchar(40) NOT NULL,
  `difficulty` enum('easy','medium','hard') NOT NULL,
  `title_en` varchar(150) NOT NULL,
  `title_bn` varchar(150) NOT NULL,
  `description_en` text NOT NULL,
  `description_bn` text NOT NULL,
  `xp_reward` int(11) NOT NULL DEFAULT 0,
  `app_link` varchar(120) GENERATED ALWAYS AS (concat('codelearn://problem/',`problem_id`)) VIRTUAL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `quiz`
--

CREATE TABLE `quiz` (
  `quiz_id` int(11) NOT NULL,
  `module_id` varchar(10) NOT NULL,
  `question_en` text NOT NULL,
  `question_bn` text NOT NULL,
  `answer` varchar(255) NOT NULL,
  `app_link` varchar(120) GENERATED ALWAYS AS (concat('codelearn://quiz/',`module_id`)) VIRTUAL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `quiz_option`
--

CREATE TABLE `quiz_option` (
  `quiz_id` int(11) NOT NULL,
  `option_no` int(11) NOT NULL,
  `option_text` varchar(255) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `quiz_session`
--

CREATE TABLE `quiz_session` (
  `session_id` int(11) NOT NULL,
  `username` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `module_id` varchar(10) NOT NULL,
  `started_at` datetime(6) NOT NULL,
  `finished_at` datetime(6) DEFAULT NULL,
  `total_questions` int(11) NOT NULL,
  `answered_questions` int(11) NOT NULL DEFAULT 0,
  `correct_answers` int(11) NOT NULL DEFAULT 0,
  `is_completed` tinyint(1) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `submission`
--

CREATE TABLE `submission` (
  `submission_id` int(11) NOT NULL,
  `username` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `problem_id` varchar(40) NOT NULL,
  `submitted_at` datetime(6) NOT NULL,
  `passed` tinyint(1) NOT NULL,
  `code` mediumtext DEFAULT NULL,
  `language` varchar(10) DEFAULT NULL
) ;

-- --------------------------------------------------------

--
-- Table structure for table `test_case`
--

CREATE TABLE `test_case` (
  `problem_id` varchar(40) NOT NULL,
  `case_no` int(11) NOT NULL,
  `input` text NOT NULL,
  `expected_output` text NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `username` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `email` varchar(100) DEFAULT NULL,
  `salt` char(32) NOT NULL,
  `password_hash` char(64) NOT NULL,
  `xp` int(11) NOT NULL DEFAULT 0,
  `streak` int(11) NOT NULL DEFAULT 0,
  `last_activity_date` date DEFAULT NULL
) ;

-- --------------------------------------------------------

--
-- Table structure for table `user_contest`
--

CREATE TABLE `user_contest` (
  `username` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `contest_id` varchar(40) NOT NULL,
  `started_at` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `user_lesson`
--

CREATE TABLE `user_lesson` (
  `username` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `lesson_id` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `user_problem`
--

CREATE TABLE `user_problem` (
  `username` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `problem_id` varchar(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `user_quiz`
--

CREATE TABLE `user_quiz` (
  `username` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
  `quiz_id` int(11) NOT NULL,
  `result` enum('correct','incorrect') NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Stand-in structure for view `vb_contest_counts`
-- (See below for the actual view)
--
CREATE TABLE `vb_contest_counts` (
`username` varchar(50)
,`contest_id` varchar(40)
,`contest_title` varchar(150)
,`module_id` varchar(10)
,`started_at` datetime(6)
,`problems_solved` bigint(21)
,`total_problems` bigint(21)
,`total_submissions` bigint(21)
,`wrong_submissions` bigint(21)
);

-- --------------------------------------------------------

--
-- Stand-in structure for view `vb_module_counts`
-- (See below for the actual view)
--
CREATE TABLE `vb_module_counts` (
`username` varchar(50)
,`module_id` varchar(10)
,`lessons_done` bigint(21)
,`lessons_total` bigint(21)
,`quizzes_answered` bigint(21)
,`quizzes_correct` bigint(21)
,`quizzes_total` bigint(21)
,`quiz_sittings` bigint(21)
,`completed_sittings` bigint(21)
,`best_sitting_score` int(11)
);

-- --------------------------------------------------------

--
-- Stand-in structure for view `vb_student_counts`
-- (See below for the actual view)
--
CREATE TABLE `vb_student_counts` (
`username` varchar(50)
,`email` varchar(100)
,`xp` int(11)
,`streak` int(11)
,`level` bigint(11)
,`lessons_done` bigint(21)
,`lessons_total` bigint(21)
,`quizzes_answered` bigint(21)
,`quizzes_correct` bigint(21)
,`quizzes_total` bigint(21)
,`quiz_sets_completed_in_one_sitting` bigint(21)
,`contests_started` bigint(21)
,`problems_solved` bigint(21)
,`problems_total` bigint(21)
);

-- --------------------------------------------------------

--
-- Stand-in structure for view `v_contest_participation`
-- (See below for the actual view)
--
CREATE TABLE `v_contest_participation` (
`username` varchar(50)
,`contest_id` varchar(40)
,`contest_title` varchar(150)
,`module_id` varchar(10)
,`started_at` datetime(6)
,`problems_solved` bigint(21)
,`total_problems` bigint(21)
,`all_problems_solved` varchar(3)
,`total_submissions` bigint(21)
,`wrong_submissions` bigint(21)
,`contest_link` varchar(60)
);

-- --------------------------------------------------------

--
-- Stand-in structure for view `v_module_progress`
-- (See below for the actual view)
--
CREATE TABLE `v_module_progress` (
`username` varchar(50)
,`module_id` varchar(10)
,`lessons_done` bigint(21)
,`lessons_total` bigint(21)
,`all_lessons_done` varchar(3)
,`quizzes_answered` bigint(21)
,`quizzes_correct` bigint(21)
,`quizzes_total` bigint(21)
,`all_quizzes_answered` varchar(3)
,`quiz_sittings` bigint(21)
,`quiz_completed_in_one_sitting` varchar(3)
,`best_sitting_score` int(11)
,`lessons_link` varchar(29)
,`quiz_link` varchar(27)
);

-- --------------------------------------------------------

--
-- Stand-in structure for view `v_student_overview`
-- (See below for the actual view)
--
CREATE TABLE `v_student_overview` (
`username` varchar(50)
,`email` varchar(100)
,`xp` int(11)
,`streak` int(11)
,`level` bigint(11)
,`lessons_done` bigint(21)
,`lessons_total` bigint(21)
,`all_lessons_done` varchar(3)
,`quizzes_answered` bigint(21)
,`quizzes_correct` bigint(21)
,`quizzes_total` bigint(21)
,`quiz_sets_completed_in_one_sitting` bigint(21)
,`contests_started` bigint(21)
,`problems_solved` bigint(21)
,`problems_total` bigint(21)
);

-- --------------------------------------------------------

--
-- Structure for view `vb_contest_counts`
--
DROP TABLE IF EXISTS `vb_contest_counts`;

CREATE ALGORITHM=UNDEFINED  SQL SECURITY DEFINER VIEW `vb_contest_counts`  AS SELECT `uc`.`username` AS `username`, `uc`.`contest_id` AS `contest_id`, `c`.`title_en` AS `contest_title`, `c`.`module_id` AS `module_id`, `uc`.`started_at` AS `started_at`, (select count(0) from (`user_problem` `up` join `problem` `p` on(`p`.`problem_id` = `up`.`problem_id`)) where `up`.`username` = `uc`.`username` and `p`.`contest_id` = `uc`.`contest_id`) AS `problems_solved`, (select count(0) from `problem` `p` where `p`.`contest_id` = `uc`.`contest_id`) AS `total_problems`, (select count(0) from (`submission` `s` join `problem` `p` on(`p`.`problem_id` = `s`.`problem_id`)) where `s`.`username` = `uc`.`username` and `p`.`contest_id` = `uc`.`contest_id`) AS `total_submissions`, (select count(0) from (`submission` `s` join `problem` `p` on(`p`.`problem_id` = `s`.`problem_id`)) where `s`.`username` = `uc`.`username` and `p`.`contest_id` = `uc`.`contest_id` and `s`.`passed` = 0) AS `wrong_submissions` FROM (`user_contest` `uc` left join `contest` `c` on(`c`.`contest_id` = `uc`.`contest_id`)) ;

-- --------------------------------------------------------

--
-- Structure for view `vb_module_counts`
--
DROP TABLE IF EXISTS `vb_module_counts`;

CREATE ALGORITHM=UNDEFINED  SQL SECURITY DEFINER VIEW `vb_module_counts`  AS SELECT `u`.`username` AS `username`, `m`.`module_id` AS `module_id`, (select count(0) from (`user_lesson` `ul` join `lesson` `l` on(`l`.`lesson_id` = `ul`.`lesson_id`)) where `ul`.`username` = `u`.`username` and `l`.`module_id` = `m`.`module_id`) AS `lessons_done`, (select count(0) from `lesson` `l` where `l`.`module_id` = `m`.`module_id`) AS `lessons_total`, (select count(0) from (`user_quiz` `uq` join `quiz` `q` on(`q`.`quiz_id` = `uq`.`quiz_id`)) where `uq`.`username` = `u`.`username` and `q`.`module_id` = `m`.`module_id`) AS `quizzes_answered`, (select count(0) from (`user_quiz` `uq` join `quiz` `q` on(`q`.`quiz_id` = `uq`.`quiz_id`)) where `uq`.`username` = `u`.`username` and `q`.`module_id` = `m`.`module_id` and `uq`.`result` = 'correct') AS `quizzes_correct`, (select count(0) from `quiz` `q` where `q`.`module_id` = `m`.`module_id`) AS `quizzes_total`, (select count(0) from `quiz_session` `qs` where `qs`.`username` = `u`.`username` and `qs`.`module_id` = `m`.`module_id`) AS `quiz_sittings`, (select count(0) from `quiz_session` `qs` where `qs`.`username` = `u`.`username` and `qs`.`module_id` = `m`.`module_id` and `qs`.`is_completed` = 1) AS `completed_sittings`, (select max(`qs`.`correct_answers`) from `quiz_session` `qs` where `qs`.`username` = `u`.`username` and `qs`.`module_id` = `m`.`module_id` and `qs`.`is_completed` = 1) AS `best_sitting_score` FROM (`users` `u` join `module` `m`) ;

-- --------------------------------------------------------

--
-- Structure for view `vb_student_counts`
--
DROP TABLE IF EXISTS `vb_student_counts`;

CREATE ALGORITHM=UNDEFINED  SQL SECURITY DEFINER VIEW `vb_student_counts`  AS SELECT `u`.`username` AS `username`, `u`.`email` AS `email`, `u`.`xp` AS `xp`, `u`.`streak` AS `streak`, `u`.`xp` DIV 100 + 1 AS `level`, (select count(0) from `user_lesson` `ul` where `ul`.`username` = `u`.`username`) AS `lessons_done`, (select count(0) from `lesson`) AS `lessons_total`, (select count(0) from `user_quiz` `uq` where `uq`.`username` = `u`.`username`) AS `quizzes_answered`, (select count(0) from `user_quiz` `uq` where `uq`.`username` = `u`.`username` and `uq`.`result` = 'correct') AS `quizzes_correct`, (select count(0) from `quiz`) AS `quizzes_total`, (select count(distinct `qs`.`module_id`) from `quiz_session` `qs` where `qs`.`username` = `u`.`username` and `qs`.`is_completed` = 1) AS `quiz_sets_completed_in_one_sitting`, (select count(0) from `user_contest` `uc` where `uc`.`username` = `u`.`username`) AS `contests_started`, (select count(0) from `user_problem` `up` where `up`.`username` = `u`.`username`) AS `problems_solved`, (select count(0) from `problem`) AS `problems_total` FROM `users` AS `u` ;

-- --------------------------------------------------------

--
-- Structure for view `v_contest_participation`
--
DROP TABLE IF EXISTS `v_contest_participation`;

CREATE ALGORITHM=UNDEFINED  SQL SECURITY DEFINER VIEW `v_contest_participation`  AS SELECT `vb_contest_counts`.`username` AS `username`, `vb_contest_counts`.`contest_id` AS `contest_id`, `vb_contest_counts`.`contest_title` AS `contest_title`, `vb_contest_counts`.`module_id` AS `module_id`, `vb_contest_counts`.`started_at` AS `started_at`, `vb_contest_counts`.`problems_solved` AS `problems_solved`, `vb_contest_counts`.`total_problems` AS `total_problems`, CASE WHEN `vb_contest_counts`.`total_problems` > 0 AND `vb_contest_counts`.`problems_solved` >= `vb_contest_counts`.`total_problems` THEN 'Yes' ELSE 'No' END AS `all_problems_solved`, `vb_contest_counts`.`total_submissions` AS `total_submissions`, `vb_contest_counts`.`wrong_submissions` AS `wrong_submissions`, concat('codelearn://contest/',`vb_contest_counts`.`contest_id`) AS `contest_link` FROM `vb_contest_counts` ;

-- --------------------------------------------------------

--
-- Structure for view `v_module_progress`
--
DROP TABLE IF EXISTS `v_module_progress`;

CREATE ALGORITHM=UNDEFINED  SQL SECURITY DEFINER VIEW `v_module_progress`  AS SELECT `vb_module_counts`.`username` AS `username`, `vb_module_counts`.`module_id` AS `module_id`, `vb_module_counts`.`lessons_done` AS `lessons_done`, `vb_module_counts`.`lessons_total` AS `lessons_total`, CASE WHEN `vb_module_counts`.`lessons_total` > 0 AND `vb_module_counts`.`lessons_done` >= `vb_module_counts`.`lessons_total` THEN 'Yes' ELSE 'No' END AS `all_lessons_done`, `vb_module_counts`.`quizzes_answered` AS `quizzes_answered`, `vb_module_counts`.`quizzes_correct` AS `quizzes_correct`, `vb_module_counts`.`quizzes_total` AS `quizzes_total`, CASE WHEN `vb_module_counts`.`quizzes_total` > 0 AND `vb_module_counts`.`quizzes_answered` >= `vb_module_counts`.`quizzes_total` THEN 'Yes' ELSE 'No' END AS `all_quizzes_answered`, `vb_module_counts`.`quiz_sittings` AS `quiz_sittings`, CASE WHEN `vb_module_counts`.`completed_sittings` > 0 THEN 'Yes' ELSE 'No' END AS `quiz_completed_in_one_sitting`, `vb_module_counts`.`best_sitting_score` AS `best_sitting_score`, concat('codelearn://module/',`vb_module_counts`.`module_id`) AS `lessons_link`, concat('codelearn://quiz/',`vb_module_counts`.`module_id`) AS `quiz_link` FROM `vb_module_counts` ;

-- --------------------------------------------------------

--
-- Structure for view `v_student_overview`
--
DROP TABLE IF EXISTS `v_student_overview`;

CREATE ALGORITHM=UNDEFINED  SQL SECURITY DEFINER VIEW `v_student_overview`  AS SELECT `vb_student_counts`.`username` AS `username`, `vb_student_counts`.`email` AS `email`, `vb_student_counts`.`xp` AS `xp`, `vb_student_counts`.`streak` AS `streak`, `vb_student_counts`.`level` AS `level`, `vb_student_counts`.`lessons_done` AS `lessons_done`, `vb_student_counts`.`lessons_total` AS `lessons_total`, CASE WHEN `vb_student_counts`.`lessons_total` > 0 AND `vb_student_counts`.`lessons_done` >= `vb_student_counts`.`lessons_total` THEN 'Yes' ELSE 'No' END AS `all_lessons_done`, `vb_student_counts`.`quizzes_answered` AS `quizzes_answered`, `vb_student_counts`.`quizzes_correct` AS `quizzes_correct`, `vb_student_counts`.`quizzes_total` AS `quizzes_total`, `vb_student_counts`.`quiz_sets_completed_in_one_sitting` AS `quiz_sets_completed_in_one_sitting`, `vb_student_counts`.`contests_started` AS `contests_started`, `vb_student_counts`.`problems_solved` AS `problems_solved`, `vb_student_counts`.`problems_total` AS `problems_total` FROM `vb_student_counts` ;

--
-- Indexes for dumped tables
--

--
-- Indexes for table `admin_config`
--
ALTER TABLE `admin_config`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `app_session`
--
ALTER TABLE `app_session`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_session_user` (`logged_in_user`);

--
-- Indexes for table `contest`
--
ALTER TABLE `contest`
  ADD PRIMARY KEY (`contest_id`),
  ADD KEY `idx_contest_module` (`module_id`);

--
-- Indexes for table `leaderboard`
--
ALTER TABLE `leaderboard`
  ADD PRIMARY KEY (`leaderboard_id`),
  ADD UNIQUE KEY `uq_leaderboard_contest_user` (`contest_id`,`username`),
  ADD KEY `idx_leaderboard_user` (`username`);

--
-- Indexes for table `lesson`
--
ALTER TABLE `lesson`
  ADD PRIMARY KEY (`lesson_id`),
  ADD KEY `idx_lesson_module` (`module_id`);

--
-- Indexes for table `module`
--
ALTER TABLE `module`
  ADD PRIMARY KEY (`module_id`);

--
-- Indexes for table `problem`
--
ALTER TABLE `problem`
  ADD PRIMARY KEY (`problem_id`),
  ADD KEY `idx_problem_contest` (`contest_id`);

--
-- Indexes for table `quiz`
--
ALTER TABLE `quiz`
  ADD PRIMARY KEY (`quiz_id`),
  ADD KEY `idx_quiz_module` (`module_id`);

--
-- Indexes for table `quiz_option`
--
ALTER TABLE `quiz_option`
  ADD PRIMARY KEY (`quiz_id`,`option_no`);

--
-- Indexes for table `quiz_session`
--
ALTER TABLE `quiz_session`
  ADD PRIMARY KEY (`session_id`),
  ADD KEY `idx_qsession_user_module` (`username`,`module_id`),
  ADD KEY `fk_qsession_module` (`module_id`);

--
-- Indexes for table `submission`
--
ALTER TABLE `submission`
  ADD PRIMARY KEY (`submission_id`),
  ADD KEY `idx_submission_user_problem` (`username`,`problem_id`),
  ADD KEY `idx_submission_problem` (`problem_id`);

--
-- Indexes for table `test_case`
--
ALTER TABLE `test_case`
  ADD PRIMARY KEY (`problem_id`,`case_no`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`username`),
  ADD UNIQUE KEY `uq_users_email` (`email`);

--
-- Indexes for table `user_contest`
--
ALTER TABLE `user_contest`
  ADD PRIMARY KEY (`username`,`contest_id`),
  ADD KEY `fk_uc_contest` (`contest_id`);

--
-- Indexes for table `user_lesson`
--
ALTER TABLE `user_lesson`
  ADD PRIMARY KEY (`username`,`lesson_id`),
  ADD KEY `fk_ul_lesson` (`lesson_id`);

--
-- Indexes for table `user_problem`
--
ALTER TABLE `user_problem`
  ADD PRIMARY KEY (`username`,`problem_id`),
  ADD KEY `fk_up_problem` (`problem_id`);

--
-- Indexes for table `user_quiz`
--
ALTER TABLE `user_quiz`
  ADD PRIMARY KEY (`username`,`quiz_id`),
  ADD KEY `fk_uq_quiz` (`quiz_id`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `leaderboard`
--
ALTER TABLE `leaderboard`
  MODIFY `leaderboard_id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `quiz_session`
--
ALTER TABLE `quiz_session`
  MODIFY `session_id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `submission`
--
ALTER TABLE `submission`
  MODIFY `submission_id` int(11) NOT NULL AUTO_INCREMENT;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `app_session`
--
ALTER TABLE `app_session`
  ADD CONSTRAINT `fk_session_user` FOREIGN KEY (`logged_in_user`) REFERENCES `users` (`username`) ON DELETE SET NULL;

--
-- Constraints for table `contest`
--
ALTER TABLE `contest`
  ADD CONSTRAINT `fk_contest_module` FOREIGN KEY (`module_id`) REFERENCES `module` (`module_id`);

--
-- Constraints for table `leaderboard`
--
ALTER TABLE `leaderboard`
  ADD CONSTRAINT `fk_leaderboard_contest` FOREIGN KEY (`contest_id`) REFERENCES `contest` (`contest_id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_leaderboard_user` FOREIGN KEY (`username`) REFERENCES `users` (`username`) ON DELETE CASCADE;

--
-- Constraints for table `lesson`
--
ALTER TABLE `lesson`
  ADD CONSTRAINT `fk_lesson_module` FOREIGN KEY (`module_id`) REFERENCES `module` (`module_id`);

--
-- Constraints for table `problem`
--
ALTER TABLE `problem`
  ADD CONSTRAINT `fk_problem_contest` FOREIGN KEY (`contest_id`) REFERENCES `contest` (`contest_id`) ON DELETE CASCADE;

--
-- Constraints for table `quiz`
--
ALTER TABLE `quiz`
  ADD CONSTRAINT `fk_quiz_module` FOREIGN KEY (`module_id`) REFERENCES `module` (`module_id`);

--
-- Constraints for table `quiz_option`
--
ALTER TABLE `quiz_option`
  ADD CONSTRAINT `fk_option_quiz` FOREIGN KEY (`quiz_id`) REFERENCES `quiz` (`quiz_id`) ON DELETE CASCADE;

--
-- Constraints for table `quiz_session`
--
ALTER TABLE `quiz_session`
  ADD CONSTRAINT `fk_qsession_module` FOREIGN KEY (`module_id`) REFERENCES `module` (`module_id`),
  ADD CONSTRAINT `fk_qsession_user` FOREIGN KEY (`username`) REFERENCES `users` (`username`) ON DELETE CASCADE;

--
-- Constraints for table `submission`
--
ALTER TABLE `submission`
  ADD CONSTRAINT `fk_sub_problem` FOREIGN KEY (`problem_id`) REFERENCES `problem` (`problem_id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_sub_user` FOREIGN KEY (`username`) REFERENCES `users` (`username`) ON DELETE CASCADE;

--
-- Constraints for table `test_case`
--
ALTER TABLE `test_case`
  ADD CONSTRAINT `fk_case_problem` FOREIGN KEY (`problem_id`) REFERENCES `problem` (`problem_id`) ON DELETE CASCADE;

--
-- Constraints for table `user_contest`
--
ALTER TABLE `user_contest`
  ADD CONSTRAINT `fk_uc_contest` FOREIGN KEY (`contest_id`) REFERENCES `contest` (`contest_id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_uc_user` FOREIGN KEY (`username`) REFERENCES `users` (`username`) ON DELETE CASCADE;

--
-- Constraints for table `user_lesson`
--
ALTER TABLE `user_lesson`
  ADD CONSTRAINT `fk_ul_lesson` FOREIGN KEY (`lesson_id`) REFERENCES `lesson` (`lesson_id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_ul_user` FOREIGN KEY (`username`) REFERENCES `users` (`username`) ON DELETE CASCADE;

--
-- Constraints for table `user_problem`
--
ALTER TABLE `user_problem`
  ADD CONSTRAINT `fk_up_problem` FOREIGN KEY (`problem_id`) REFERENCES `problem` (`problem_id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_up_user` FOREIGN KEY (`username`) REFERENCES `users` (`username`) ON DELETE CASCADE;

--
-- Constraints for table `user_quiz`
--
ALTER TABLE `user_quiz`
  ADD CONSTRAINT `fk_uq_quiz` FOREIGN KEY (`quiz_id`) REFERENCES `quiz` (`quiz_id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_uq_user` FOREIGN KEY (`username`) REFERENCES `users` (`username`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
