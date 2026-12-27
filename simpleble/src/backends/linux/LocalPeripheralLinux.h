#pragma once

#include <atomic>
#include <map>
#include <memory>
#include <mutex>
#include <optional>
#include <set>
#include <string>
#include <vector>

#include <simplebluez/standard/Adapter.h>
#include <simplebluez/standard/Advertisement.h>
#include <simplebluez/standard/CustomRoot.h>
#include <simplebluez/standard/ServiceManager.h>
#include <kvn_safe_callback.hpp>

#include "../common/LocalPeripheralBase.h"

namespace SimpleBLE::Local {

class ServiceLinux;

class PeripheralLinux : public PeripheralBase {
  public:
    PeripheralLinux(std::shared_ptr<SimpleBluez::Adapter> adapter, std::string name);
    ~PeripheralLinux() override;

    void* underlying() const override;

    void add_advertised_service(BluetoothUUID service_uuid) override;
    void add_advertised_service(std::vector<BluetoothUUID> service_uuids) override;
    void set_advertised_manufacturer_data(uint16_t company_id, ByteArray data) override;
    void set_advertised_service_data(BluetoothUUID service_uuid, ByteArray data) override;
    void set_connectable(bool connectable) override;
    void set_advertisement_local_name(std::optional<std::string> local_name);

    std::shared_ptr<ServiceBase> add_service(BluetoothUUID uuid) override;
    std::vector<std::shared_ptr<ServiceBase>> services() override;
    void remove_all_services() override;

    void start() override;
    void stop() override;

    bool is_started() override;
    bool is_advertising() override;

    void set_callback_on_client_connected(
        std::function<void(BluetoothAddress client_address)> on_client_connected) override;
    void set_callback_on_client_disconnected(
        std::function<void(BluetoothAddress client_address)> on_client_disconnected) override;

    void handle_connected_changed(const BluetoothAddress& address, bool connected);

  private:
    std::shared_ptr<SimpleBluez::Adapter> _adapter;
    std::shared_ptr<SimpleBluez::CustomRoot> _root;
    std::shared_ptr<SimpleBluez::ServiceManager> _service_manager;
    std::shared_ptr<SimpleBluez::Advertisement> _bluez_advertisement;
    std::string _name;

    std::vector<BluetoothUUID> _advertised_service_uuids;
    std::map<uint16_t, ByteArray> _advertised_manufacturer_data;
    std::map<BluetoothUUID, ByteArray> _advertised_service_data;
    bool _connectable = true;
    std::optional<std::string> _advertisement_local_name;
    std::vector<std::shared_ptr<ServiceLinux>> _services;
    size_t _next_service_id{0};
    std::atomic_bool _started{false};
    mutable std::mutex _lifecycle_mutex;

    std::set<BluetoothAddress> _connected_clients;
    std::mutex _clients_mutex;
    kvn::safe_callback<void(BluetoothAddress)> _callback_on_client_connected;
    kvn::safe_callback<void(BluetoothAddress)> _callback_on_client_disconnected;

    void _ensure_mutable() const;
};

}  // namespace SimpleBLE::Local
