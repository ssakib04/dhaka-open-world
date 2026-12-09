#include "dow/traffic_logic.h"

#include "json_min.hpp"

#include <cmath>
#include <fstream>
#include <set>
#include <sstream>

namespace dow {
namespace {

const std::set<std::string> kControls = {
    "uncontrolled", "give_way", "stop", "signal", "police", "roundabout",
};

std::string read_file(const std::string& path, std::string& error) {
  std::ifstream in(path);
  if (!in) {
    error = "cannot open " + path;
    return {};
  }
  std::ostringstream ss;
  ss << in.rdbuf();
  return ss.str();
}

std::string dir_of(const std::string& path) {
  const auto slash = path.find_last_of("/\\");
  if (slash == std::string::npos) {
    return ".";
  }
  return path.substr(0, slash);
}

bool require_version(const json::Value& root, std::string& error) {
  const json::Value* schema = root.find("schema");
  const json::Value* version = root.find("schema_version");
  if (schema == nullptr || schema->kind != json::Value::Kind::String ||
      version == nullptr || version->kind != json::Value::Kind::String) {
    error = "schema and schema_version are required";
    return false;
  }
  if (schema->s != "dow-road-graph/1.1" || version->s != "1.1") {
    error = "unsupported schema_version " + version->s;
    return false;
  }
  return true;
}

bool parse_vec3_array(const json::Value& arr, std::vector<GraphVec3>& out, std::string& error) {
  if (arr.kind != json::Value::Kind::Array) {
    error = "centerline is not an array";
    return false;
  }
  for (const json::Value& point : arr.a) {
    if (point.kind != json::Value::Kind::Array || point.a.size() < 2 ||
        point.a[0].kind != json::Value::Kind::Number || point.a[1].kind != json::Value::Kind::Number) {
      error = "centerline point is not numeric";
      return false;
    }
    GraphVec3 v;
    v.x = point.a[0].n;
    v.y = point.a[1].n;
    v.z = point.a.size() > 2 && point.a[2].kind == json::Value::Kind::Number ? point.a[2].n : 0;
    out.push_back(v);
  }
  return true;
}

bool parse_edge(const json::Value& item, DirectedEdge& edge, std::string& error) {
  const json::Value* id = item.find("id");
  const json::Value* from = item.find("from");
  const json::Value* to = item.find("to");
  const json::Value* wl = item.find("widthL");
  const json::Value* wr = item.find("widthR");
  if (id == nullptr || from == nullptr || to == nullptr || wl == nullptr || wr == nullptr) {
    error = "edge missing id, from, to, or widths";
    return false;
  }
  if (id->kind != json::Value::Kind::Number || from->kind != json::Value::Kind::Number ||
      to->kind != json::Value::Kind::Number || wl->kind != json::Value::Kind::Number ||
      wr->kind != json::Value::Kind::Number) {
    error = "edge id or width is not numeric";
    return false;
  }
  edge.id = static_cast<std::int64_t>(id->n);
  edge.from = static_cast<std::int64_t>(from->n);
  edge.to = static_cast<std::int64_t>(to->n);
  edge.width_l = wl->n;
  edge.width_r = wr->n;
  if (const json::Value* src = item.find("widthL_src"); src && src->kind == json::Value::Kind::String) {
    edge.width_l_src = src->s;
  }
  if (const json::Value* src = item.find("widthR_src"); src && src->kind == json::Value::Kind::String) {
    edge.width_r_src = src->s;
  }
  if (const json::Value* cls = item.find("class"); cls && cls->kind == json::Value::Kind::String) {
    edge.road_class = cls->s;
  }
  if (const json::Value* one = item.find("one_way"); one && one->kind == json::Value::Kind::Bool) {
    edge.one_way = one->b;
  }
  if (const json::Value* line = item.find("centerline"); line != nullptr) {
    if (!parse_vec3_array(*line, edge.centerline, error)) {
      return false;
    }
  }
  return true;
}

bool parse_node(const json::Value& item, JunctionNode& node, std::string& error) {
  const json::Value* id = item.find("id");
  const json::Value* control = item.find("control");
  if (id == nullptr || id->kind != json::Value::Kind::Number || control == nullptr ||
      control->kind != json::Value::Kind::String) {
    error = "node missing id or control";
    return false;
  }
  if (!kControls.count(control->s)) {
    error = "unknown junction control " + control->s;
    return false;
  }
  node.id = static_cast<std::int64_t>(id->n);
  node.control = control->s;
  if (const json::Value* src = item.find("control_src"); src && src->kind == json::Value::Kind::String) {
    node.control_src = src->s;
  }
  if (const json::Value* x = item.find("x"); x && x->kind == json::Value::Kind::Number) {
    node.x = x->n;
  }
  if (const json::Value* y = item.find("y"); y && y->kind == json::Value::Kind::Number) {
    node.y = y->n;
  }
  if (const json::Value* z = item.find("z"); z && z->kind == json::Value::Kind::Number) {
    node.z = z->n;
  }
  return true;
}

void parse_signals(const json::Value& root, std::vector<SignalFeature>& out) {
  const json::Value* pois = root.find("pois");
  if (pois == nullptr || pois->kind != json::Value::Kind::Array) {
    return;
  }
  for (const json::Value& poi : pois->a) {
    const json::Value* type = poi.find("type");
    if (type == nullptr || type->kind != json::Value::Kind::String || type->s != "signal") {
      continue;
    }
    SignalFeature feature;
    if (const json::Value* edge = poi.find("edge"); edge && edge->kind == json::Value::Kind::Number) {
      feature.edge = static_cast<std::int64_t>(edge->n);
    }
    if (const json::Value* s = poi.find("s_m"); s && s->kind == json::Value::Kind::Number) {
      feature.s_m = s->n;
    }
    if (const json::Value* side = poi.find("side"); side && side->kind == json::Value::Kind::String) {
      feature.side = side->s;
    }
    out.push_back(feature);
  }
}

void parse_restrictions(const json::Value& root, std::vector<RestrictionRecord>& out) {
  const json::Value* items = root.find("restrictions");
  if (items == nullptr || items->kind != json::Value::Kind::Array) {
    return;
  }
  for (const json::Value& item : items->a) {
    RestrictionRecord record;
    if (const json::Value* id = item.find("osm_relation_id"); id && id->kind == json::Value::Kind::Number) {
      record.osm_relation_id = static_cast<std::int64_t>(id->n);
    }
    if (const json::Value* flag = item.find("conflicts_with_oneway");
        flag && flag->kind == json::Value::Kind::Bool) {
      record.conflicts_with_oneway = flag->b;
    }
    if (const json::Value* resolved = item.find("resolved"); resolved && resolved->kind == json::Value::Kind::Bool) {
      record.resolved = resolved->b;
    }
    // Data only. A conflict is never inverted or applied.
    record.applied = false;
    if (record.conflicts_with_oneway) {
      record.resolved = false;
    }
    out.push_back(record);
  }
}

bool parse_chunk(const json::Value& root, RoadGraph& graph, std::string& error) {
  if (!require_version(root, error)) {
    return false;
  }
  const json::Value* edges = root.find("edges");
  if (edges == nullptr || edges->kind != json::Value::Kind::Array) {
    error = "chunk has no edges array";
    return false;
  }
  for (const json::Value& item : edges->a) {
    DirectedEdge edge;
    if (!parse_edge(item, edge, error)) {
      return false;
    }
    graph.edges.push_back(std::move(edge));
  }
  if (const json::Value* nodes = root.find("nodes"); nodes && nodes->kind == json::Value::Kind::Array) {
    for (const json::Value& item : nodes->a) {
      JunctionNode node;
      if (!parse_node(item, node, error)) {
        return false;
      }
      graph.nodes.push_back(std::move(node));
    }
  }
  parse_signals(root, graph.signals);
  parse_restrictions(root, graph.restrictions);
  return true;
}

}  // namespace

Result<RoadGraph, std::string> load_graph(const std::string& manifest_path, double dt) {
  if (!(dt > 0.0)) {
    return Result<RoadGraph, std::string>::err("dt must be > 0");
  }
  std::string error;
  const std::string text = read_file(manifest_path, error);
  if (!error.empty()) {
    return Result<RoadGraph, std::string>::err(error);
  }
  json::Value manifest;
  json::Parser parser(text);
  if (!parser.parse(manifest, error)) {
    return Result<RoadGraph, std::string>::err(error);
  }
  if (!require_version(manifest, error)) {
    return Result<RoadGraph, std::string>::err(error);
  }
  RoadGraph graph;
  graph.schema = manifest.find("schema")->s;
  graph.schema_version = manifest.find("schema_version")->s;
  if (const json::Value* side = manifest.find("drivingSide"); side && side->kind == json::Value::Kind::String) {
    graph.driving_side = side->s;
  }
  const json::Value* chunks = manifest.find("chunks");
  if (chunks == nullptr || chunks->kind != json::Value::Kind::Array || chunks->a.empty()) {
    return Result<RoadGraph, std::string>::err("manifest chunks array is required");
  }
  const std::string folder = dir_of(manifest_path);
  for (const json::Value& chunk_name : chunks->a) {
    if (chunk_name.kind != json::Value::Kind::String) {
      return Result<RoadGraph, std::string>::err("chunk name is not a string");
    }
    const std::string chunk_path = folder + "/" + chunk_name.s;
    std::string chunk_error;
    const std::string chunk_text = read_file(chunk_path, chunk_error);
    if (!chunk_error.empty()) {
      return Result<RoadGraph, std::string>::err(chunk_error);
    }
    json::Value chunk;
    json::Parser chunk_parser(chunk_text);
    if (!chunk_parser.parse(chunk, chunk_error)) {
      return Result<RoadGraph, std::string>::err(chunk_error);
    }
    if (!parse_chunk(chunk, graph, chunk_error)) {
      return Result<RoadGraph, std::string>::err(chunk_error);
    }
  }
  return Result<RoadGraph, std::string>::ok(std::move(graph));
}

namespace {

double segment_length(const GraphVec3& a, const GraphVec3& b) {
  const double dx = b.x - a.x;
  const double dy = b.y - a.y;
  const double dz = b.z - a.z;
  return std::sqrt(dx * dx + dy * dy + dz * dz);
}

GraphVec3 lerp_point(const GraphVec3& a, const GraphVec3& b, double t) {
  GraphVec3 out;
  out.x = a.x + (b.x - a.x) * t;
  out.y = a.y + (b.y - a.y) * t;
  out.z = a.z + (b.z - a.z) * t;
  return out;
}

}  // namespace

Result<int, std::string> step_followers(const RoadGraph& graph, std::vector<LaneFollower>& followers, double dt) {
  if (!(dt > 0.0)) {
    return Result<int, std::string>::err("dt must be > 0");
  }
  int advanced = 0;
  for (LaneFollower& follower : followers) {
    const DirectedEdge* edge = nullptr;
    for (const DirectedEdge& candidate : graph.edges) {
      if (candidate.id == follower.edge_id) {
        edge = &candidate;
        break;
      }
    }
    if (edge == nullptr || edge->centerline.size() < 2) {
      return Result<int, std::string>::err("follower edge is missing");
    }
    double length = 0.0;
    for (std::size_t i = 1; i < edge->centerline.size(); ++i) {
      length += segment_length(edge->centerline[i - 1], edge->centerline[i]);
    }
    follower.s_m += follower.speed_mps * dt;
    if (follower.s_m < 0.0) {
      follower.s_m = 0.0;
    }
    if (follower.s_m > length) {
      follower.s_m = length;
    }
    double walked = 0.0;
    follower.pose = edge->centerline.front();
    for (std::size_t i = 1; i < edge->centerline.size(); ++i) {
      const double span = segment_length(edge->centerline[i - 1], edge->centerline[i]);
      if (walked + span >= follower.s_m || i + 1 == edge->centerline.size()) {
        const double t = span > 0.0 ? (follower.s_m - walked) / span : 0.0;
        const double clamped = t < 0.0 ? 0.0 : (t > 1.0 ? 1.0 : t);
        follower.pose = lerp_point(edge->centerline[i - 1], edge->centerline[i], clamped);
        break;
      }
      walked += span;
    }
    ++advanced;
  }
  return Result<int, std::string>::ok(advanced);
}

}  // namespace dow
