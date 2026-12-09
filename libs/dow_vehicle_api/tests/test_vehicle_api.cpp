#include "dow/vehicle.h"

#include <iostream>

namespace {

int g_failures = 0;

void check(bool cond, const char* text, int line) {
  if (!cond) {
    std::cerr << "FAIL " << line << " " << text << "\n";
    ++g_failures;
  }
}

#define CHECK(cond) check(static_cast<bool>(cond), #cond, __LINE__)

class MockVehicle final : public dow::IVehicle, public dow::IVehicleEntry {
 public:
  explicit MockVehicle(dow::DowId id) : id_(id) {}

  dow::DowId id() const override { return id_; }

  void set_control(const dow::VehicleControl& control) override { ai_ = control; }

  dow::VehicleState state() const override {
    dow::VehicleState s;
    s.id = id_;
    s.pos_enu = pos_;
    s.yaw_rad = yaw_;
    s.speed_mps = speed_;
    s.health01 = 1.f;
    s.lod = lod_;
    return s;
  }

  void set_lod(dow::VehicleLod lod) override { lod_ = lod; }

  dow::Result<dow::EnterGrant, dow::EnterError> RequestEnter(dow::DowId player, int seat) override {
    if (occupied_) {
      return dow::Result<dow::EnterGrant, dow::EnterError>::err(dow::EnterError::Occupied);
    }
    occupied_ = true;
    player_ = player;
    seat_ = seat;
    dow::EnterGrant grant;
    grant.seat_id = seat;
    grant.seat_world_pose = {1.0, 2.0, 3.0};
    return dow::Result<dow::EnterGrant, dow::EnterError>::ok(grant);
  }

  dow::Result<dow::ExitGrant, dow::ExitError> RequestExit(dow::DowId player, int seat,
                                                          const std::string& preferred_side) override {
    if (!handed_ || player != player_ || seat != seat_) {
      return dow::Result<dow::ExitGrant, dow::ExitError>::err(dow::ExitError::Busy);
    }
    dow::ExitGrant grant;
    if (preferred_side == "right") {
      grant.world_pose = {4.0, 0.0, 0.0};
    } else if (preferred_side == "left") {
      grant.world_pose = {-4.0, 0.0, 0.0};
    } else {
      grant.world_pose = {0.0, 0.0, 4.0};
    }
    grant.yaw_rad = 0.5;
    return dow::Result<dow::ExitGrant, dow::ExitError>::ok(grant);
  }

  void HandOverInput(dow::DowId player, int seat) override {
    if (player == player_ && seat == seat_) {
      handed_ = true;
    }
  }

  void SuspendInput(dow::DowId) override { suspended_ = true; }

  void ResumeInput(dow::DowId) override { suspended_ = false; }

  void ReleaseInput(dow::DowId player) override {
    if (player == player_) {
      handed_ = false;
      occupied_ = false;
    }
  }

  dow::VehicleControl ai_{};
  bool handed_ = false;
  bool suspended_ = false;

 private:
  dow::DowId id_ = 0;
  dow::DowId player_ = 0;
  int seat_ = 0;
  bool occupied_ = false;
  dow::VehicleLod lod_ = dow::VehicleLod::Kinematic;
  dow::Vec3d pos_{};
  double yaw_ = 0;
  double speed_ = 0;
};

}  // namespace

int main() {
  MockVehicle vehicle(42);
  CHECK(vehicle.id() == 42);
  CHECK(vehicle.state().lod == dow::VehicleLod::Kinematic);

  vehicle.set_lod(dow::VehicleLod::Simplified);
  CHECK(vehicle.state().lod == dow::VehicleLod::Simplified);
  vehicle.set_lod(dow::VehicleLod::FullPhysics);
  CHECK(vehicle.state().lod == dow::VehicleLod::FullPhysics);

  dow::VehicleControl ai;
  ai.throttle = 0.5f;
  ai.horn = true;
  ai.gear = 1;
  vehicle.set_control(ai);
  CHECK(vehicle.ai_.horn);
  CHECK(vehicle.ai_.throttle == 0.5f);
  CHECK(vehicle.ai_.gear == 1);

  dow::DrivingInput player_input;
  player_input.look_yaw = 0.25f;
  player_input.horn = true;
  CHECK(player_input.look_yaw == 0.25f);
  // VehicleControl has no look field. This assignment would not compile if one were added
  // and then read here by mistake. The horn flag is the AI field only.
  CHECK(player_input.horn);

  auto denied_exit = vehicle.RequestExit(7, 0, "right");
  CHECK(!denied_exit.ok());
  CHECK(denied_exit.error() == dow::ExitError::Busy);

  auto entered = vehicle.RequestEnter(7, 0);
  CHECK(entered.ok());
  CHECK(entered.value().seat_world_pose.x == 1.0);

  auto occupied = vehicle.RequestEnter(8, 0);
  CHECK(!occupied.ok());
  CHECK(occupied.error() == dow::EnterError::Occupied);

  vehicle.HandOverInput(7, 0);
  CHECK(vehicle.handed_);
  vehicle.SuspendInput(7);
  CHECK(vehicle.suspended_);
  vehicle.ResumeInput(7);
  CHECK(!vehicle.suspended_);

  auto exit_grant = vehicle.RequestExit(7, 0, "right");
  CHECK(exit_grant.ok());
  CHECK(exit_grant.value().world_pose.x == 4.0);

  vehicle.ReleaseInput(7);
  CHECK(!vehicle.handed_);

  if (g_failures != 0) {
    std::cerr << g_failures << " failed\n";
    return 1;
  }
  std::cout << "PASS dow_vehicle_api_tests\n";
  return 0;
}
