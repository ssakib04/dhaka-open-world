#pragma once

// Engine-free vehicle contracts.
// Language: C++20, as in ADR-002 and docs/architecture/coding-standards.md
// (feature/architecture 57b2845). No engine headers.
//
// IVehicle method names follow the Architect's snake_case header, with
// request_enter/exit removed by the later Architect ruling.
// IVehicleEntry method names follow Gameplay (RequestEnter and the rest).

#include "dow/result.h"

#include <cstdint>
#include <string>

namespace dow {

using DowId = std::uint64_t;

struct Vec3d {
  double x = 0;
  double y = 0;
  double z = 0;
};

enum class VehicleLod { Kinematic, Simplified, FullPhysics };

// AI / traffic → vehicle. No look.
struct VehicleControl {
  float throttle = 0.f;  // 0..1
  float brake = 0.f;     // 0..1
  float steer = 0.f;     // -1..1
  bool handbrake = false;
  std::int8_t gear = 0;  // -1 reverse, 0 neutral, 1.. forward
  bool horn = false;     // AI honking
};

// Player only. Defined here; Gameplay calls IVehicleEntry and does not write this.
struct DrivingInput {
  float throttle = 0.f;
  float brake = 0.f;
  float steer = 0.f;
  bool handbrake = false;
  bool horn = false;
  std::int8_t gear = 0;
  float look_yaw = 0.f;    // seated look, radians
  float look_pitch = 0.f;  // seated look, radians
};

struct VehicleState {
  DowId id = 0;
  Vec3d pos_enu{};
  double yaw_rad = 0;
  double speed_mps = 0;
  float health01 = 1.f;
  VehicleLod lod = VehicleLod::Kinematic;
};

struct EnterGrant {
  int seat_id = 0;
  Vec3d seat_world_pose{};
};

struct ExitGrant {
  Vec3d world_pose{};
  double yaw_rad = 0;
};

enum class EnterError { Occupied, Locked, TooFast, Destroyed, Unavailable };

enum class ExitError { NoValidPoint, Busy, Destroyed };

// AI/traffic contract. request_enter and exit are not on this type.
class IVehicle {
 public:
  virtual ~IVehicle() = default;
  virtual DowId id() const = 0;
  virtual void set_control(const VehicleControl& control) = 0;
  virtual VehicleState state() const = 0;
  virtual void set_lod(VehicleLod lod) = 0;
};

// Player contract. Names match Gameplay docs.
class IVehicleEntry {
 public:
  virtual ~IVehicleEntry() = default;
  virtual Result<EnterGrant, EnterError> RequestEnter(DowId player, int seat) = 0;
  virtual Result<ExitGrant, ExitError> RequestExit(DowId player, int seat,
                                                    const std::string& preferred_side) = 0;
  virtual void HandOverInput(DowId player, int seat) = 0;
  virtual void SuspendInput(DowId player) = 0;
  virtual void ResumeInput(DowId player) = 0;
  virtual void ReleaseInput(DowId player) = 0;
};

}  // namespace dow
