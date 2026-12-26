#pragma once

#include <simpleble/Types.h>
#include <cstdint>
#include <map>
#include <set>
#include <string>

namespace SimpleBLE {

struct advertising_data_t {
    std::string identifier;
    BluetoothAddressType address_type;
    BluetoothAddress mac_address;
    bool connectable;
    bool scan_response = false;  // The fields came from a scan response rather than the advertisement.
    bool scannable = true;       // A scan response may follow this advertisement.
    int16_t rssi;
    int16_t tx_power;

    std::map<uint16_t, ByteArray> manufacturer_data;
    std::map<BluetoothUUID, ByteArray> service_data;
    std::set<BluetoothUUID> service_uuids;
};

}  // namespace SimpleBLE
