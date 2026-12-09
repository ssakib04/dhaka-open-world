#pragma once

// Engine-free road-graph loader for schema dow-road-graph/1.1.
// Every public function takes dt in seconds. No engine headers.

#include "dow/result.h"

#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace dow {

struct GraphVec3 {
  double x = 0;
  double y = 0;
  double z = 0;
};

struct DirectedEdge {
  std::int64_t id = 0;
  std::int64_t from = 0;
  std::int64_t to = 0;
  double width_l = 0;
  double width_r = 0;
  std::string width_l_src;
  std::string width_r_src;
  std::string road_class;
  bool one_way = false;
  std::vector<GraphVec3> centerline;
};

struct JunctionNode {
  std::int64_t id = 0;
  std::string control;
  std::string control_src;
  std::optional<double> x;
  std::optional<double> y;
  std::optional<double> z;
};

struct SignalFeature {
  std::int64_t edge = 0;
  double s_m = 0;
  std::string side;
};

struct RestrictionRecord {
  std::int64_t osm_relation_id = 0;
  bool conflicts_with_oneway = false;
  bool resolved = false;
  bool applied = false;  // always false: conflicting restrictions stay data
};

struct RoadGraph {
  std::string schema;
  std::string schema_version;
  std::string driving_side;
  std::vector<DirectedEdge> edges;
  std::vector<JunctionNode> nodes;
  std::vector<SignalFeature> signals;
  std::vector<RestrictionRecord> restrictions;
};

// dt must be > 0. It is the caller's fixed step and is not used to resample geometry.
Result<RoadGraph, std::string> load_graph(const std::string& manifest_path, double dt);

// One kinematic vehicle following a loaded edge. s_m is metres along the centerline.
struct LaneFollower {
  std::int64_t edge_id = 0;
  double s_m = 0;
  double speed_mps = 0;
  GraphVec3 pose{};
};

// Advance followers by speed_mps * dt. The caller uses 0.05 s (20 Hz).
// A follower stops at the end of its edge. No next edge is invented.
Result<int, std::string> step_followers(const RoadGraph& graph, std::vector<LaneFollower>& followers, double dt);

}  // namespace dow
