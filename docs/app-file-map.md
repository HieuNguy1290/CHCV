# Bản đồ tệp ứng dụng TuHoc

Tra theo tên màn hình hoặc chức năng. Mở **tệp đầu tiên** ở dòng phù hợp, tìm lớp hoặc hàm được nêu, rồi theo điểm gọi sang tệp liên quan nếu cần. Các đường dẫn tính từ thư mục chứa `main.py`. Bản đồ dựa trên mã nguồn hiện tại. Với các phần có cả màn xem và trình soạn, chọn dòng theo thao tác gây lỗi.

## Khởi động, tài khoản và điều hướng

| Màn hình hoặc chức năng | Tệp đầu tiên | Tệp liên quan |
| --- | --- | --- |
| Khởi động hoặc thoát app | `main.py` → `tuhoc/app/main.py` (`App`) | `tuhoc/paths.py` xác định đường dẫn dự án. Nếu lỗi xảy ra khi đóng phiên Pygame, xem phần Cửa sổ bên dưới. |
| Tài khoản / Hồ sơ học viên | `tuhoc/app/profile_ui.py` (`ProfilePage`), giao diện danh sách và thao tác hồ sơ | `tuhoc/app/main.py` (`App.show_profiles`, `Storage`), mở màn và lưu hồ sơ SQLite. |
| Chọn môn và màn tải môn | `tuhoc/app/subject_ui.py` (`SubjectPage`) | `tuhoc/app/subject_loading_screen.py` dựng màn tải. `tuhoc/lessons/unified_subjects.py` xác định thư viện môn và media. |
| Trang chủ | `tuhoc/ui/home_ui.py` | `tuhoc/ui/home_glass.py` dựng phần hiển thị HomeGlass. `tuhoc/app/main.py` nối các hành động vào app. |
| Thanh bên, chuyển trang và chuyển cảnh | `tuhoc/ui/ui_shell.py` (`AppShell`) | `tuhoc/app/main.py` điều phối màn hình. `tuhoc/ui/stage.py` chứa `Navigator` và scene. `tuhoc/app/navigation_profiler.py` đo điều hướng. |
| Cài đặt hiển thị | `tuhoc/app/main.py` (tìm `display_settings`) | `tuhoc/ui/app_theme.py`, `tuhoc/ui/theme_config.py`, `tuhoc/ui/ui_tokens.py` cho chủ đề, màu và kích cỡ. |

## Trang bài học, Bài luyện và học liệu

| Màn hình hoặc chức năng | Tệp đầu tiên | Tệp liên quan |
| --- | --- | --- |
| Bản đồ bài học, chọn chủ đề và Lesson/Level | `tuhoc/lessons/lesson_map_ui.py` | `tuhoc/lessons/lesson_flow.py` đi theo Lesson. `tuhoc/lessons/level_flow.py` đi theo Level. `tuhoc/lessons/lesson_display_names.py` xử lý tên hiển thị. |
| Màn Học, đọc và xem nội dung Lesson/Level | `tuhoc/lessons/pygame_lesson_window.py` | `tuhoc/lessons/lesson_flow.py` và `tuhoc/lessons/level_flow.py` mở nội dung. `tuhoc/lessons/lesson_wrap_layout.py` bố trí văn bản. |
| Màn Học, Hình + nội dung, hình vẽ và tô sáng | `tuhoc/lessons/pygame_lesson_window.py` khi xem, `tuhoc/studio/multi_block_editor.py` khi soạn | `tuhoc/lessons/image_children.py` xử lý dữ liệu phần con. `tuhoc/lessons/lesson_canvas_math.py` xử lý tọa độ neo và khoảng ký tự. |
| Bắt đầu bài luyện, chuyển câu, nộp và khôi phục nháp | `tuhoc/lessons/upgrade_v2.py` (`GameAppMixin.start_session`, `session_quiz`, `session_finish`) | `tuhoc/lessons/lesson_flow.py` và `tuhoc/lessons/level_flow.py` là lối vào. `tuhoc/storage/quiz_draft_store.py` lưu nháp. |
| Hiển thị và thao tác trả lời một dạng bài | `tuhoc/exercises/pygame_exercises.py` (tìm mã dạng câu tại điểm phân luồng) | `tuhoc/exercises/new_exercise_runtime.py` và các renderer chuyên biệt ở bảng bên dưới. |
| Nội dung câu hỏi, nút trả lời, focus và phóng ảnh | `tuhoc/exercises/question_prompt.py`, `tuhoc/exercises/question_rich_text.py` cho đề bài | `tuhoc/exercises/exercise_buttons.py`, `tuhoc/exercises/exercise_focus_ui.py`, `tuhoc/exercises/exercise_image_zoom.py` theo thao tác. |
| Phản hồi đúng/sai và kết quả cuối bài luyện | `tuhoc/exercises/pygame_results.py` và `tuhoc/exercises/dragon_feedback.py` | `tuhoc/lessons/upgrade_v2.py` điều khiển phiên và lưu kết quả qua `LearningService`. |
| Tiến độ Lesson/Level, học liệu môn | `tuhoc/lessons/upgrade_v2.py` (`LearningService`, `Curriculum`) | `tuhoc/app/main.py` (`Storage`) lưu tiến trình SQLite. `tuhoc/lessons/unified_subjects.py` tìm thư viện và media của môn. |
| Quản lý thẻ từ vựng và học Flashcard | `tuhoc/app/main.py` (tìm `start_flashcard_session`, `rename_flashcard_deck`, `create_custom_deck`) | `tuhoc/lessons/flashcard_pygame.py` dựng phiên. `tuhoc/lessons/flashcard_logic.py` xử lý logic học. `tuhoc/lessons/flashcard_themes.py` và `tuhoc/lessons/card_media.py` xử lý chủ đề và ảnh thẻ. |
| Từ vựng nổi và đồng bộ | `tuhoc/lessons/floating_vocabulary.py` | `tuhoc/lessons/vocab_sync.py` và `tuhoc/app/main.py` (`Storage`) xử lý dữ liệu từ vựng. |
| Trò chơi học tập | `tuhoc/lessons/minigames.py` hoặc `tuhoc/lessons/modern_games.py` theo trò | `tuhoc/app/main.py` ghép các lớp trò chơi vào app. Tìm tên trò tại điểm gọi để chọn tệp. |

### Tìm renderer theo dạng bài

Bắt đầu tại `tuhoc/exercises/pygame_exercises.py` để xác nhận đường gọi. Mở module tương ứng dưới đây khi lỗi nằm trong thao tác hoặc hiển thị của dạng đó.

| Dạng bài | Tệp chuyên biệt |
| --- | --- |
| Chọn một hoặc nhiều đáp án | `tuhoc/exercises/pygame_exercises.py`, `tuhoc/exercises/multi_select_extension.py` |
| Danh sách thả xuống, danh sách trong dòng | `tuhoc/exercises/dropdown_extension.py`, `tuhoc/exercises/inline_dropdown_extension.py`, `tuhoc/exercises/dropdown_inline_logic.py` |
| Nghe chọn ảnh | `tuhoc/exercises/listening_image_choice.py`, `tuhoc/exercises/listening_image_extension.py` |
| Chọn chữ theo ảnh, viết theo ảnh, câu theo ảnh | `tuhoc/exercises/image_letter_pick_extension.py`, `tuhoc/exercises/image_write_extension.py`, `tuhoc/exercises/image_sentence_extension.py` |
| Điền nhiều ô, gạch chân | `tuhoc/exercises/multi_fill_blanks_extension.py`, `tuhoc/exercises/underline_extension.py` |
| Nối cặp và các dạng kéo thả hoặc xếp thứ tự | `tuhoc/exercises/pygame_exercises.py`, `tuhoc/exercises/new_exercise_runtime.py`, `tuhoc/exercises/matching_widget.py` cho giao diện nối |

Tra [danh mục dạng bài và bố cục](../agents/skills/tuhoc-development/references/tuhoc-reference.md#danh-mục-dạng-bài-và-bố-cục) khi cần tìm mã dạng câu hoặc hợp đồng dữ liệu.

## Thư viện của tôi, Bài đọc và Chính tả

| Màn hình hoặc chức năng | Tệp đầu tiên | Tệp liên quan |
| --- | --- | --- |
| Danh sách và chi tiết học liệu trong Thư viện của tôi | `tuhoc/library/ui_mixin.py` (`LibraryMixin`) | `tuhoc/library/models.py`, `tuhoc/library/store.py` quản lý nội dung, JSON và media. |
| Soạn chủ đề, bài đọc và từ khó trong Thư viện | `tuhoc/library/ui_editor.py` | `tuhoc/library/text_split.py` tách câu. `tuhoc/library/store.py` lưu dữ liệu. |
| Đọc bài trong Thư viện | `tuhoc/library/reading_view.py` | `tuhoc/lessons/pygame_embedded_reader.py` dựng trình đọc nhúng. `tuhoc/library/progress.py` lưu tiến trình. |
| Nghe và chép trong Thư viện | `tuhoc/library/dictation_view.py` | `tuhoc/library/audio.py` phát âm thanh. `tuhoc/library/dictation_check.py` đối chiếu bài làm. `tuhoc/lessons/dictation_vi.py` là lối vào và luồng chính tả cũ. |
| Trình soạn Bài đọc của Lesson | `tuhoc/lessons/reading_editor.py`, `tuhoc/lessons/pygame_reading_studio.py` | `tuhoc/lessons/reading_pygame_transition.py` nối luồng sang Pygame. `tuhoc/lessons/pygame_embedded_reader.py` hiển thị bài đọc. |

## Kiểm tra, Bộ đề và kết quả

| Màn hình hoặc chức năng | Tệp đầu tiên | Tệp liên quan |
| --- | --- | --- |
| Chọn kiểu kiểm tra, rút đề theo M1–M5 | `tuhoc/exams/exam_mode_picker.py` | `tuhoc/exams/exam_bank.py` chọn câu và xác thực ngân hàng. `tuhoc/app/main.py` nối lối vào kiểm tra. |
| Ngân hàng câu hỏi kiểm tra và gói ngân hàng | `tuhoc/exams/exam_editor.py`, `tuhoc/exams/exam_bank_pygame.py` | `tuhoc/exams/exam_bank.py` và `tuhoc/exams/bank_packages.py` xử lý dữ liệu và gói. |
| Danh sách và soạn Bộ đề cố định | `tuhoc/exams/fixed_exam_page.py` cho danh sách, `tuhoc/exams/fixed_exam_editor.py` cho trình soạn | `tuhoc/exams/fixed_exam_store.py` lưu Bộ đề. `tuhoc/exams/fixed_exam_packages.py` xử lý gói Bộ đề. |
| Làm bài kiểm tra, cuộn đề, chuyển câu, đếm giờ và nộp | `tuhoc/exams/exam_pygame.py` (`ExamUI`) | `tuhoc/exams/exam_document.py` xử lý tài liệu đề. `tuhoc/exams/exam_grading.py` chấm điểm. `tuhoc/exams/exam_bank.py` lưu kết quả. |
| Lịch sử làm bài, ôn câu sai | `tuhoc/ui/quiz_history_ui.py`, `tuhoc/ui/wrong_answers_ui.py` | `tuhoc/exams/exam_history_bridge.py` cung cấp kết quả kiểm tra. `tuhoc/exercises/pygame_review_panel.py`, `tuhoc/exercises/new_exercise_review.py`, `tuhoc/exercises/review_normalize.py` phục vụ hiển thị và ôn bài luyện. |
| Thống kê học tập | `tuhoc/ui/learning_analytics_ui.py`, `tuhoc/ui/ui_results_dashboard.py` | `tuhoc/ui/result_insights.py` xử lý thông tin tổng hợp. |

## Quản trị, Studio và nhập/xuất học liệu

| Màn hình hoặc chức năng | Tệp đầu tiên | Tệp liên quan |
| --- | --- | --- |
| Quản trị nội dung và danh sách trong Studio | `tuhoc/studio/admin_editor.py`, `tuhoc/studio/studio_list.py` | `tuhoc/storage/content_manager.py` quản lý học liệu. |
| Soạn bài nhiều khối và soạn câu hỏi Level | `tuhoc/studio/multi_block_editor.py` cho khối bài. `tuhoc/lessons/level_flow.py` cho điểm vào soạn câu | `tuhoc/studio/new_exercise_editors.py` chứa biểu mẫu dạng bài. `tuhoc/studio/exercise_authoring_help.py` chứa hướng dẫn soạn. |
| Chỉnh bố cục câu hỏi, chọn thành phần và xem thử | `tuhoc/studio/question_layout_editor.py` | `tuhoc/studio/layout_registry.py` chọn thành phần chỉnh được. `tuhoc/studio/token_picker.py` chọn token. `tuhoc/studio/studio_live_preview.py` xử lý xem thử. |
| Kéo, căn, zoom, cuộn và sửa chữ trong bố cục | `tuhoc/studio/layout_edit_geometry.py`, `tuhoc/studio/layout_scroll_extent.py` | `tuhoc/studio/layout_render.py` chiếu tọa độ. `tuhoc/studio/layout_images.py` xử lý ảnh. `tuhoc/studio/layout_typography.py`, `tuhoc/studio/studio_text_format.py` xử lý chữ. |
| Lưu bố cục, mẫu, di trú, vùng bấm khi làm bài | `tuhoc/studio/question_layout_store.py`, `tuhoc/studio/question_layout_runtime.py` | `tuhoc/studio/layout_templates.py` chứa mẫu. `tuhoc/studio/extras_render.py` xử lý nội dung tĩnh. `tuhoc/exercises/exercise_layout.py` áp dụng bố cục trong bài luyện. `tools/migrations/layout_migrate.py` phục vụ di trú. |
| Gói học liệu và gói câu hỏi Lesson/Level | `tuhoc/ui/question_package_dialog.py`, `tuhoc/ui/level_package_actions.py` | `tuhoc/storage/question_packages.py` xử lý gói. `tuhoc/storage/safe_storage.py` phục vụ ghi JSON và khôi phục. Gói ngân hàng kiểm tra và Bộ đề có luồng riêng ở phần Kiểm tra. |
| Dựng hoặc nhập câu hỏi từ ảnh | [Skill nhập bài từ ảnh](../agents/skills/tuhoc-image-quiz-import/SKILL.md) | `tools/local_agent/__main__.py` là điểm chạy. `tools/local_agent/image_quiz.py` xử lý lô ảnh. `tools/fixtures/build_image_quiz_drafts.py` dựng và nhập gói đã duyệt. |

## Thành phần dùng chung, cửa sổ và đóng gói

| Khi cần sửa | Tệp đầu tiên | Tệp liên quan |
| --- | --- | --- |
| Nhãn tiếng Việt, nút, hộp thoại, phím tắt | `tuhoc/ui/strings_vi.py`, `tuhoc/ui/ui_components.py`, `tuhoc/ui/ui_dialogs.py`, `tuhoc/ui/ui_keys.py` | `tuhoc/ui/ui_errors.py` cho lỗi, `tuhoc/ui/ui_grid.py` cho bố trí, `tuhoc/ui/ui_tokens.py` cho token. |
| Nền, ảnh giao diện và hiệu ứng chuyển động | `tuhoc/ui/theme_backdrop.py`, `tuhoc/ui/theme_images.py`, `tuhoc/ui/ui_motion.py` | `tuhoc/ui/stage.py`, `tuhoc/ui/panel_animations.py`, `tuhoc/ui/card_motion.py`, `tuhoc/ui/icon_animations.py`, `tuhoc/ui/streamed_image.py` theo thành phần. |
| Cuộn dùng chung | `tuhoc/ui/wheel_scroll.py`, `tuhoc/ui/drag_scroll.py` cho Tk. `tuhoc/exercises/pygame_scroll.py` cho Pygame | Nếu lỗi chỉ có trong Chỉnh bố cục, bắt đầu với `tuhoc/studio/layout_scroll_extent.py`. |
| DPI, IME, focus, mở hoặc đóng cửa sổ | `tuhoc/app/main.py` cho cửa sổ Tk. `tuhoc/exercises/pygame_window_utils.py` cho Pygame | `tuhoc/exercises/pygame_session_guard.py` quản lý quyền sở hữu phiên. `tuhoc/ui/pygame_exit_dialog.py` dựng hộp thoại thoát. Xác nhận trong renderer nếu lỗi chỉ xảy ra ở một màn. |
| Phát âm thanh, waveform và thu âm/quay màn hình | `tuhoc/lessons/learning_audio.py` cho bài học, `tuhoc/exercises/pygame_media_support.py` cho bài luyện | `tuhoc/ui/waveform_player.py`, `tuhoc/exercises/pygame_waveform.py` dựng dạng sóng. `tuhoc/ui/floating_recorder.py`, `tuhoc/storage/recording_tools.py`, `tools/audio/recorder_app.py` phục vụ thu âm và quay màn hình. |
| Bản cài Windows và gói cập nhật | `setup/build_windows.py`, `setup/build_patch.py` | `setup/windows.iss`, `setup/update.iss` là kịch bản cài đặt. `tuhoc/paths.py` xử lý đường dẫn ứng dụng. |

Để chọn ca kiểm thử, tra [bảng tác vụ và kiểm thử](../agents/skills/tuhoc-development/references/tuhoc-reference.md#làm-việc-tiết-kiệm-usage). Để mô tả lỗi theo màn hình, xem [hướng dẫn gửi yêu cầu](prompt-guide.md).
