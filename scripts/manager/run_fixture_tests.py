#!/usr/bin/env python3
# Copyright (c) 2026 Shadow (ShadCorvino) | SPDX-License-Identifier: MIT
"""Reproduce the selected synthetic regression and archive tests; never target physical cards."""
import os, unittest
if not hasattr(os,"sync"):
    # Windows synthetic fixtures; Linux uses its actual filesystem sync.
    os.sync=lambda:None
loader=unittest.TestLoader()
names=["test_manager_integration.Fixture."+name for name in (
    "test_system_tools_lazy_diagnostics_refresh_and_read_only",
    "test_system_log_view_and_explicit_export",
    "test_theme_live_switch_persistence_and_language",
    "test_sort_preserves_marked_files_and_x_review",
    "test_language_save_and_reopen",
    "test_menu_immediate_startup_no_scan",
    "test_save_view_english_and_portuguese",
    "test_save_manager_all_actions",
    "test_result_waits_for_input_and_restore_navigation",
)]
suite=loader.loadTestsFromNames(names+["test_manager_saves","test_manager_system","test_manager_archive","test_manager_archive_ui","test_manager_v05","test_manager_v06"])
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
