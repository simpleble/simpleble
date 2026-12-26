#include <gtest/gtest.h>

#include "backends/common/ServiceBase.h"
#include "backends/dongl/PeripheralDongl.h"

#include <chrono>
#include <cstring>
#include <future>
#include <map>
#include <string>
#include <thread>

using namespace std::chrono_literals;

namespace {

std::map<SimpleBLE::BluetoothUUID, SimpleBLE::ByteArray> advertised_service_map(
    SimpleBLE::PeripheralDongl& peripheral) {
    std::map<SimpleBLE::BluetoothUUID, SimpleBLE::ByteArray> result;
    for (const auto& service : peripheral.advertised_services()) {
        result.emplace(service->uuid(), service->data());
    }
    return result;
}

}  // namespace

TEST(PeripheralDongl, PasskeyDisplayRunsOffEventThread) {
    std::promise<std::thread::id> displayed;
    auto display_thread = displayed.get_future();

    SimpleBLE::PeripheralDongl peripheral(nullptr, {});
    peripheral.set_passkey_display_callback(
        [&](const std::string& passkey) {
            EXPECT_EQ(passkey, "123456");
            displayed.set_value(std::this_thread::get_id());
        });

    simpleble_PasskeyDisplayEvt evt{};
    std::strcpy(evt.passkey, "123456");
    evt.match_request = false;
    peripheral.notify_passkey_display(evt);

    ASSERT_EQ(display_thread.wait_for(2s), std::future_status::ready);
    EXPECT_NE(display_thread.get(), std::this_thread::get_id());
}

TEST(PeripheralDongl, ScanResponseServiceDataBeatsAdvertisedServiceUuid) {
    const SimpleBLE::BluetoothUUID uuid = "12345678-1234-5678-1234-56789abcdef0";

    SimpleBLE::Dongl::advertising_data_t adv{};
    adv.scannable = true;
    adv.service_uuids.insert(uuid);

    SimpleBLE::Dongl::advertising_data_t scan_rsp{};
    scan_rsp.scan_response = true;
    scan_rsp.service_data[uuid] = SimpleBLE::ByteArray("MyDevice");

    SimpleBLE::PeripheralDongl peripheral(nullptr, adv);
    peripheral.update_advertising_data(scan_rsp);

    auto services = advertised_service_map(peripheral);
    ASSERT_EQ(services.size(), 1u);
    EXPECT_EQ(services.at(uuid), SimpleBLE::ByteArray("MyDevice"));
}

TEST(PeripheralDongl, AdvertisedServiceDataWinsOverScanResponseServiceData) {
    const SimpleBLE::BluetoothUUID uuid = "12345678-1234-5678-1234-56789abcdef0";
    const SimpleBLE::BluetoothUUID empty_uuid = "12345678-1234-5678-1234-56789abcdef1";

    SimpleBLE::Dongl::advertising_data_t adv{};
    adv.scannable = true;
    adv.service_data[uuid] = SimpleBLE::ByteArray("FromAdv");
    adv.service_data[empty_uuid] = SimpleBLE::ByteArray();

    SimpleBLE::Dongl::advertising_data_t scan_rsp{};
    scan_rsp.scan_response = true;
    scan_rsp.service_data[uuid] = SimpleBLE::ByteArray("FromScanRsp");
    scan_rsp.service_data[empty_uuid] = SimpleBLE::ByteArray("FromScanRsp");

    SimpleBLE::PeripheralDongl peripheral(nullptr, adv);
    peripheral.update_advertising_data(scan_rsp);

    auto services = advertised_service_map(peripheral);
    ASSERT_EQ(services.size(), 2u);
    EXPECT_EQ(services.at(uuid), SimpleBLE::ByteArray("FromAdv"));
    EXPECT_EQ(services.at(empty_uuid), SimpleBLE::ByteArray());
}

TEST(PeripheralDongl, RemovedScanResponseServiceDataFallsBackToBareUuid) {
    const SimpleBLE::BluetoothUUID uuid = "12345678-1234-5678-1234-56789abcdef0";
    const SimpleBLE::BluetoothUUID scan_only_uuid = "12345678-1234-5678-1234-56789abcdef2";

    SimpleBLE::Dongl::advertising_data_t adv{};
    adv.scannable = true;
    adv.service_uuids.insert(uuid);

    SimpleBLE::Dongl::advertising_data_t scan_rsp{};
    scan_rsp.scan_response = true;
    scan_rsp.service_data[uuid] = SimpleBLE::ByteArray("MyDevice");
    scan_rsp.service_uuids.insert(scan_only_uuid);

    SimpleBLE::PeripheralDongl peripheral(nullptr, adv);
    peripheral.update_advertising_data(scan_rsp);

    auto services = advertised_service_map(peripheral);
    ASSERT_EQ(services.size(), 2u);
    EXPECT_EQ(services.at(uuid), SimpleBLE::ByteArray("MyDevice"));
    EXPECT_EQ(services.at(scan_only_uuid), SimpleBLE::ByteArray());

    // A later scan response omitting the service data clears it while keeping the advertised UUID.
    SimpleBLE::Dongl::advertising_data_t empty_scan_rsp{};
    empty_scan_rsp.scan_response = true;
    peripheral.update_advertising_data(empty_scan_rsp);

    services = advertised_service_map(peripheral);
    ASSERT_EQ(services.size(), 1u);
    EXPECT_EQ(services.at(uuid), SimpleBLE::ByteArray());
}
