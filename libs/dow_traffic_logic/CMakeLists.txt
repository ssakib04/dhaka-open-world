add_library(dow_traffic_logic src/traffic_logic.cpp)
target_include_directories(dow_traffic_logic
  PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include
  PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_link_libraries(dow_traffic_logic PUBLIC dow_vehicle_api)

add_executable(dow_traffic_logic_tests tests/test_loader.cpp)
target_link_libraries(dow_traffic_logic_tests PRIVATE dow_traffic_logic)
target_compile_definitions(dow_traffic_logic_tests PRIVATE
  DOW_FIXTURE_DIR="${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures")
add_test(NAME dow_traffic_logic_tests COMMAND dow_traffic_logic_tests)
