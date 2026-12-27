#pragma once

#include <functional>
#include <memory>
#include <vector>

#include <simpleble/export.h>

#include <simpleble/Exceptions.h>
#include <simpleble/Types.h>
#include <simpleble/local/Service.h>

namespace SimpleBLE::Local {

class PeripheralBase;

/**
 * Local BLE peripheral hosted by this process.
 *
 * `SimpleBLE::Peripheral` is a remote device discovered by this host.
 * `SimpleBLE::Local::Peripheral` is this host exposing local GATT services.
 */
class SIMPLEBLE_EXPORT Peripheral {
  public:
    Peripheral() = default;
    virtual ~Peripheral() = default;

    bool initialized() const;
    void* underlying() const;

    /** Add one or more service UUIDs to the advertisement. */
    void add_advertised_service(BluetoothUUID service_uuid);
    void add_advertised_service(std::vector<BluetoothUUID> service_uuids);

    /**
     * Add manufacturer specific data to the advertisement.
     *
     * Setting data for the same company identifier again replaces it.
     */
    void set_advertised_manufacturer_data(uint16_t company_id, ByteArray data);

    /**
     * Add service data to the advertisement.
     *
     * Setting data for the same service UUID again replaces it.
     */
    void set_advertised_service_data(BluetoothUUID service_uuid, ByteArray data);

    /** Choose whether centrals can connect. Local peripherals are connectable by default. */
    void set_connectable(bool connectable);

    /** Add a primary GATT service. */
    Service add_service(BluetoothUUID uuid);
    std::vector<Service> services();
    void remove_all_services();

    /**
     * Publish services and start advertising.
     *
     * Services, characteristics, and advertising data must be configured
     * before calling `start()` and cannot be changed while started.
     */
    void start();
    void stop();

    bool is_started();
    bool is_advertising();

    /**
     * Observe clients connecting to and disconnecting from this peripheral.
     *
     * On platforms that do not expose a Bluetooth address, the value is a
     * platform-specific identifier for the remote client.
     */
    void set_callback_on_client_connected(std::function<void(BluetoothAddress client_address)> on_client_connected);
    void set_callback_on_client_disconnected(
        std::function<void(BluetoothAddress client_address)> on_client_disconnected);

  protected:
    PeripheralBase* operator->();
    const PeripheralBase* operator->() const;

    std::shared_ptr<PeripheralBase> internal_;
};

}  // namespace SimpleBLE::Local
