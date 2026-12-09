#include "dow/traffic_logic.h"

#include <iostream>
#include <string>

namespace {

int g_failures = 0;

void check(bool cond, const char* text, int line) {
  if (!cond) {
    std::cerr << "FAIL " << line << " " << text << "\n";
    ++g_failures;
  }
}

#define CHECK(cond) check(static_cast<bool>(cond), #cond, __LINE__)

std::string fixture(const char* name) {
  return std::string(DOW_FIXTURE_DIR) + "/" + name;
}

}  // namespace

int main() {
  auto bad_dt = dow::load_graph(fixture("graph_manifest.json"), 0.0);
  CHECK(!bad_dt.ok());

  auto bad_version = dow::load_graph(fixture("bad_manifest.json"), 0.05);
  CHECK(!bad_version.ok());

  auto loaded = dow::load_graph(fixture("graph_manifest.json"), 0.05);
  if (!loaded.ok()) {
    std::cerr << "FAIL load " << loaded.error() << "\n";
    return 1;
  }
  const dow::RoadGraph& graph = loaded.value();
  CHECK(graph.schema_version == "1.1");
  CHECK(graph.driving_side == "left");
  CHECK(graph.edges.size() == 2);
  CHECK(graph.edges[0].id == 25588500791296LL);
  CHECK(graph.edges[0].width_l == 2.8);
  CHECK(graph.edges[0].width_r == 2.8);
  CHECK(graph.edges[0].width_l_src == "class_default");
  CHECK(graph.edges[0].centerline.size() == 2);
  CHECK(graph.edges[0].centerline[0].x == -204.5);
  CHECK(graph.nodes.size() == 1);
  CHECK(graph.nodes[0].id == 264887534LL);
  CHECK(graph.nodes[0].control == "uncontrolled");
  CHECK(graph.signals.size() == 1);
  CHECK(graph.signals[0].edge == 25588500791296LL);
  CHECK(graph.signals[0].s_m == 18.52);
  CHECK(graph.restrictions.size() == 1);
  CHECK(graph.restrictions[0].conflicts_with_oneway);
  CHECK(!graph.restrictions[0].resolved);
  CHECK(!graph.restrictions[0].applied);

  dow::LaneFollower follower;
  follower.edge_id = 25588500791296LL;
  follower.speed_mps = 5.0;
  std::vector<dow::LaneFollower> followers{follower};
  auto zero_step = dow::step_followers(graph, followers, 0.0);
  CHECK(!zero_step.ok());
  auto stepped = dow::step_followers(graph, followers, 0.05);
  CHECK(stepped.ok());
  CHECK(stepped.value() == 1);
  CHECK(followers[0].s_m > 0.24 && followers[0].s_m < 0.26);
  CHECK(followers[0].pose.x > graph.edges[0].centerline[0].x);
  for (int i = 0; i < 4000; ++i) {
    auto again = dow::step_followers(graph, followers, 0.05);
    if (!again.ok()) {
      CHECK(false);
      break;
    }
  }
  CHECK(followers[0].s_m > 40.0);
  CHECK(followers[0].s_m < 60.0);
  const double at_end = followers[0].s_m;
  auto held = dow::step_followers(graph, followers, 0.05);
  CHECK(held.ok());
  CHECK(followers[0].s_m == at_end);

  if (g_failures != 0) {
    std::cerr << g_failures << " failed\n";
    return 1;
  }
  std::cout << "PASS dow_traffic_logic_tests\n";
  return 0;
}
