cmake_minimum_required(VERSION 3.20)
project(cinder LANGUAGES C)

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

option(CINDER_SANITIZE "Build with AddressSanitizer and UndefinedBehaviorSanitizer" OFF)

set(CINDER_SOURCES
  source/main.c
  source/arena.c
  source/buffer.c
  source/source.c
  source/diag.c
  source/output.c
  source/token.c
  source/lex.c
  source/literal.c
  source/numeric.c
  source/pp.c
  source/pp_tokens.c
  source/pp_expand.c
  source/pp_eval.c
  source/type.c
  source/ast.c
  source/parser.c
  source/const_eval.c
  source/init_shape.c
  source/static_address.c
  source/sema.c
  source/control.c
  source/hir.c
  source/hir_control.c
  source/ir.c
  source/ir_ops.c
  source/ir_verify.c
  source/ir_text.c
  source/analysis.c
  source/ssa.c
  source/ir_interp.c
  source/interp_memory.c
  source/interp_variadic.c
  source/opt.c
  source/opt_pipeline.c
  source/opt_cfg.c
  source/opt_sparse.c
  source/opt_values.c
  source/opt_strength.c
  source/opt_copy.c
  source/opt_memory.c
  source/opt_loop.c
  source/mir.c
  source/mir_select.c
  source/mir_program.c
  source/regalloc.c
  source/stack_layout.c
  source/liveness.c
  source/alloc_check.c
  source/x86_64.c
  source/abi.c
  source/debug_frame.c
  source/debug_line.c
  source/debug_type.c
  source/debug_scope.c
  source/elf64.c
  source/assembly.c
  source/driver.c
  source/dependencies.c
  source/inspect.c
)

function(cinder_target_profile target)
  target_include_directories(${target} PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/source)
  target_compile_definitions(${target} PRIVATE CINDER_VERSION="0.1.0")
  target_compile_definitions(${target} PRIVATE CINDER_RUNTIME_INCLUDE="${CMAKE_CURRENT_SOURCE_DIR}/runtime/include")
  target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Wstrict-prototypes -Wmissing-prototypes -Werror)
  if(CINDER_SANITIZE)
    target_compile_options(${target} PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
    target_link_options(${target} PRIVATE -fsanitize=address,undefined)
  endif()
endfunction()

set(CINDER_CORE_SOURCES ${CINDER_SOURCES})
list(REMOVE_ITEM CINDER_CORE_SOURCES source/main.c)
add_library(cinder_core STATIC ${CINDER_CORE_SOURCES})
cinder_target_profile(cinder_core)
add_executable(cindercc source/main.c)
cinder_target_profile(cindercc)
target_link_libraries(cindercc PRIVATE cinder_core)

include(CTest)
if(BUILD_TESTING)
  add_test(NAME cinder_smoke COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/run_smoke.sh $<TARGET_FILE:cindercc>)
  set_tests_properties(cinder_smoke PROPERTIES WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR})
  add_executable(cinder_type_graph_test tests/type_graph_test.c)
  cinder_target_profile(cinder_type_graph_test)
  target_link_libraries(cinder_type_graph_test PRIVATE cinder_core)
  add_test(NAME cinder_type_graph COMMAND cinder_type_graph_test)
  add_executable(cinder_elf_contract_test tests/elf_contract_test.c)
  cinder_target_profile(cinder_elf_contract_test)
  target_link_libraries(cinder_elf_contract_test PRIVATE cinder_core)
  add_test(NAME cinder_elf_contract COMMAND cinder_elf_contract_test ${CMAKE_CURRENT_BINARY_DIR}/elf-contract-test.o)
endif()

add_executable(cinder_ssa_probe EXCLUDE_FROM_ALL tests/ssa_probe.c)
cinder_target_profile(cinder_ssa_probe)
target_link_libraries(cinder_ssa_probe PRIVATE cinder_core)

add_executable(cinder_mir_probe EXCLUDE_FROM_ALL tests/mir_probe.c)
cinder_target_profile(cinder_mir_probe)
target_link_libraries(cinder_mir_probe PRIVATE cinder_core)

add_executable(cinder_mir_abi_probe EXCLUDE_FROM_ALL tests/mir_abi_probe.c)
cinder_target_profile(cinder_mir_abi_probe)
target_link_libraries(cinder_mir_abi_probe PRIVATE cinder_core)

add_executable(cinder_mir_scalar_probe EXCLUDE_FROM_ALL tests/mir_scalar_probe.c)
cinder_target_profile(cinder_mir_scalar_probe)
target_link_libraries(cinder_mir_scalar_probe PRIVATE cinder_core)

add_executable(cinder_mir_address_probe EXCLUDE_FROM_ALL tests/mir_address_probe.c)
cinder_target_profile(cinder_mir_address_probe)
target_link_libraries(cinder_mir_address_probe PRIVATE cinder_core)

add_executable(cinder_mir_control_probe EXCLUDE_FROM_ALL tests/mir_control_probe.c)
cinder_target_profile(cinder_mir_control_probe)
target_link_libraries(cinder_mir_control_probe PRIVATE cinder_core)

add_executable(cinder_mir_material_probe EXCLUDE_FROM_ALL tests/mir_material_probe.c)
cinder_target_profile(cinder_mir_material_probe)
target_link_libraries(cinder_mir_material_probe PRIVATE cinder_core)

add_executable(cinder_mir_storage_probe EXCLUDE_FROM_ALL tests/mir_storage_probe.c)
cinder_target_profile(cinder_mir_storage_probe)
target_link_libraries(cinder_mir_storage_probe PRIVATE cinder_core)

add_executable(cinder_mir_program_probe EXCLUDE_FROM_ALL tests/mir_program_probe.c)
cinder_target_profile(cinder_mir_program_probe)
target_link_libraries(cinder_mir_program_probe PRIVATE cinder_core)

add_executable(cinderir source/ir_main.c)
cinder_target_profile(cinderir)
target_link_libraries(cinderir PRIVATE cinder_core)

add_executable(cinder_ir_campaign EXCLUDE_FROM_ALL tests/ir_campaign.c)
cinder_target_profile(cinder_ir_campaign)
target_link_libraries(cinder_ir_campaign PRIVATE cinder_core)

add_executable(cinder_hir_probe EXCLUDE_FROM_ALL tests/hir_probe.c)
cinder_target_profile(cinder_hir_probe)
target_link_libraries(cinder_hir_probe PRIVATE cinder_core)

add_executable(cinder_unwind_probe EXCLUDE_FROM_ALL tests/unwind_probe.c)
cinder_target_profile(cinder_unwind_probe)
target_link_libraries(cinder_unwind_probe PRIVATE cinder_core)

add_executable(cinder_debug_line_probe EXCLUDE_FROM_ALL tests/debug_line_probe.c)
cinder_target_profile(cinder_debug_line_probe)
target_link_libraries(cinder_debug_line_probe PRIVATE cinder_core)

add_executable(cinder_debug_type_probe EXCLUDE_FROM_ALL tests/debug_type_probe.c)
cinder_target_profile(cinder_debug_type_probe)
target_link_libraries(cinder_debug_type_probe PRIVATE cinder_core)

add_executable(cinder_source_buffer_probe EXCLUDE_FROM_ALL tests/source_buffer_probe.c)
cinder_target_profile(cinder_source_buffer_probe)
target_link_libraries(cinder_source_buffer_probe PRIVATE cinder_core)

option(CINDER_FUZZING "Build four coverage-guided compiler targets" OFF)
if(CINDER_FUZZING)
  if(NOT CMAKE_C_COMPILER_ID MATCHES "Clang" OR NOT CINDER_SANITIZE)
    message(FATAL_ERROR "CINDER_FUZZING requires Clang and CINDER_SANITIZE=ON")
  endif()
  target_compile_options(cinder_core PRIVATE -fsanitize=fuzzer-no-link)
  set(CINDER_FUZZ_NAMES pp parser ir object)
  set(CINDER_FUZZ_STAGE 0)
  foreach(name IN LISTS CINDER_FUZZ_NAMES)
    add_executable(cinder_fuzz_${name} EXCLUDE_FROM_ALL tests/fuzz/targets.c)
    cinder_target_profile(cinder_fuzz_${name})
    target_compile_definitions(cinder_fuzz_${name} PRIVATE CINDER_FUZZ_STAGE=${CINDER_FUZZ_STAGE})
    target_compile_options(cinder_fuzz_${name} PRIVATE -fsanitize=fuzzer)
    target_link_options(cinder_fuzz_${name} PRIVATE -fsanitize=fuzzer)
    target_link_libraries(cinder_fuzz_${name} PRIVATE cinder_core)
    math(EXPR CINDER_FUZZ_STAGE "${CINDER_FUZZ_STAGE} + 1")
  endforeach()
endif()

include(GNUInstallDirs)
install(TARGETS cindercc cinderir RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
install(DIRECTORY runtime/include/
  DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}/cinder"
  FILES_MATCHING PATTERN "*.h")
