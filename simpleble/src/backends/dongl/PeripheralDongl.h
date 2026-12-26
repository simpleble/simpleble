#pragma once

#include <simpleble/Advanced.h>
#include <simpleble/Exceptions.h>
#include <simpleble/Service.h>
#include <simpleble/Types.h>
#include "PeripheralBase.h"

#include <kvn_safe_callback.hpp>
#include <kvn_safe_callback_map.hpp>
#include <kvn_scheduler.hpp>

#include <atomic>
#include <chrono>
#include <condition_variable>
#include <limits>
#include <map>
#include <memory>
#include <mutex>
#include <optional>
#include <set>

#include "AdvertisingData.h"
#include "protocol/d2h.pb.h"
#include "serial/Protocol.h"

namespace SimpleBLE {

class PeripheralDongl : public PeripheralBase {
  public:
    PeripheralDongl(std::shared_ptr<Dongl::Serial::Protocol> serial_protocol,
                    Dongl::advertising_data_t advertising_data);
    virtual ~PeripheralDongl();

    void* underlying() const override;

    virtual std::string identifier() override;
    virtual BluetoothAddress address() override;
    virtual BluetoothAddressType address_type() override;
    virtual int16_t rssi() override;
    virtual int16_t tx_power() override;
    virtual uint16_t mtu() override;

    virtual void connect() override;
    virtual void disconnect() override;
    virtual bool is_connected() override;
    virtual bool is_connectable() override;
    virtual bool is_paired() override;
    virtual void unpair() override;

    void set_passkey_request_callback(const std::function<std::optional<std::string>()>& callback);
    void set_passkey_display_callback(const std::function<void(const std::string& passkey)>& callback);
    void set_numeric_comparison_callback(const std::function<bool(const std::string& passkey)>& callback);
    void secure_connection(bool mitm);

    virtual std::vector<std::shared_ptr<ServiceBase>> available_services() override;
    virtual std::vector<std::shared_ptr<ServiceBase>> advertised_services() override;

    virtual std::map<uint16_t, ByteArray> manufacturer_data() override;

    // clang-format off
    virtual ByteArray read(BluetoothUUID const& service, BluetoothUUID const& characteristic) override;
    virtual void write_request(BluetoothUUID const& service, BluetoothUUID const& characteristic, ByteArray const& data) override;
    virtual void write_command(BluetoothUUID const& service, BluetoothUUID const& characteristic, ByteArray const& data) override;
    virtual void notify(BluetoothUUID const& service, BluetoothUUID const& characteristic, std::function<void(ByteArray payload)> callback) override;
    virtual void indicate(BluetoothUUID const& service, BluetoothUUID const& characteristic, std::function<void(ByteArray payload)> callback) override;
    virtual void unsubscribe(BluetoothUUID const& service, BluetoothUUID const& characteristic) override;

    virtual ByteArray read(BluetoothUUID const& service, BluetoothUUID const& characteristic, BluetoothUUID const& descriptor) override;
    virtual void write(BluetoothUUID const& service, BluetoothUUID const& characteristic, BluetoothUUID const& descriptor, ByteArray const& data) override;
    // clang-format on

    virtual void set_callback_on_connected(std::function<void()> on_connected) override;
    virtual void set_callback_on_disconnected(std::function<void()> on_disconnected) override;

    // Internal methods not exposed to the user.
    // TODO: Make these private and the adapter a friend.
    uint16_t conn_handle() const;
    void update_advertising_data(Dongl::advertising_data_t advertising_data);
    void notify_connected(uint16_t conn_handle);
    void notify_disconnected();
    void notify_lost();
    void notify_service_discovered(simpleble_ServiceDiscoveredEvt const& service_discovered_evt);
    void notify_characteristic_discovered(simpleble_CharacteristicDiscoveredEvt const& characteristic_discovered_evt);
    void notify_descriptor_discovered(simpleble_DescriptorDiscoveredEvt const& descriptor_discovered_evt);
    void notify_connect_complete(simpleble_ConnectCompleteEvt const& connect_complete_evt);
    void notify_value_changed(simpleble_ValueChangedEvt const& value_changed_evt);
    void notify_passkey_display(simpleble_PasskeyDisplayEvt const& passkey_display_evt);
    void notify_auth_key_request(simpleble_AuthKeyRequestEvt const& auth_key_request_evt);
    void notify_security_complete(simpleble_SecurityCompleteEvt const& security_complete_evt);

    const uint16_t BLE_CONN_HANDLE_INVALID = 0xFFFF;
    const uint16_t BLE_CONN_HANDLE_PENDING = 0xFFFE;

  private:
    struct DescriptorDefinition {
        BluetoothUUID uuid;
        uint16_t handle;
    };

    struct CharacteristicDefinition {
        BluetoothUUID uuid;
        uint16_t handle_decl;
        uint16_t handle_value;
        uint16_t handle_cccd = 0;
        bool can_read;
        bool can_write_request;
        bool can_write_command;
        bool can_notify;
        bool can_indicate;

        std::vector<DescriptorDefinition> descriptors;
    };

    struct ServiceDefinition {
        BluetoothUUID uuid;
        uint16_t start_handle;
        uint16_t end_handle;
        std::vector<CharacteristicDefinition> characteristics;
    };

    static constexpr std::chrono::milliseconds CONNECT_TIMEOUT{10000};
    static constexpr std::chrono::milliseconds CONNECT_RESULT_MARGIN{5000};
    static constexpr std::chrono::milliseconds SECURITY_RESULT_TIMEOUT{35000};
    static constexpr std::chrono::milliseconds DISCONNECT_TIMEOUT{7000};

    void _resolve_missing_uuids();

    ServiceDefinition& _find_service_from_handle(uint16_t handle);
    CharacteristicDefinition& _find_characteristic_from_handle(uint16_t handle);
    CharacteristicDefinition& _find_characteristic_from_uuid(BluetoothUUID const& service,
                                                             BluetoothUUID const& characteristic);
    DescriptorDefinition& _find_descriptor_from_uuid(BluetoothUUID const& service, BluetoothUUID const& characteristic,
                                                     BluetoothUUID const& descriptor);
    void _send_auth_key_reply(uint16_t conn_handle, uint32_t request_id, const std::vector<uint8_t>& key, bool accept);
    void _enqueue(std::function<void()> func);

    std::atomic<uint16_t> _conn_handle{BLE_CONN_HANDLE_INVALID};  // Written by the serial reader thread.
    std::atomic_bool _connection_announced = false;
    uint16_t _mtu = 0;
    std::string _identifier;
    bool _identifier_complete = false;
    BluetoothAddress _address;
    BluetoothAddressType _address_type;
    int16_t _rssi;
    // Advertising fields are written by the serial reader thread during scans and read by user threads.
    mutable std::mutex _advertising_mutex;
    bool _connectable;

    // Fields of the latest advertisement and the latest scan response. Like the OS backends, the peripheral reports
    // what is currently advertised, so a field that stops being advertised disappears.
    struct PacketFields {
        int16_t tx_power = std::numeric_limits<int16_t>::min();
        std::map<uint16_t, ByteArray> manufacturer_data;
        std::map<BluetoothUUID, ByteArray> service_data;
        std::set<BluetoothUUID> service_uuids;
    };
    PacketFields _advertisement;
    PacketFields _scan_response;

    std::vector<ServiceDefinition> _services;
    std::optional<simpleble_ConnectCompleteEvt> _connect_result;
    bool _connect_pending = false;  // Guarded by connection_mutex_.
    bool _lost = false;             // Guarded by connection_mutex_.
    std::optional<simpleble_SecurityCompleteEvt> _security_result;
    uint8_t _security_request_id = 0;  // Guarded by connection_mutex_. Zero when no request is pending.

    std::shared_ptr<Dongl::Serial::Protocol> _serial_protocol;

    std::condition_variable connection_cv_;
    std::mutex connection_mutex_;
    std::condition_variable disconnection_cv_;
    std::mutex disconnection_mutex_;
    kvn::safe_callback<std::optional<std::string>()> passkey_request_callback_;
    kvn::safe_callback<void(const std::string& passkey)> passkey_display_callback_;
    kvn::safe_callback<bool(const std::string& passkey)> numeric_comparison_callback_;
    // Runs work that issues Dongl commands off the serial reader thread, which must stay free to receive responses.
    // Started on first use: the adapter keeps a peripheral for every address it has seen.
    std::mutex scheduler_mutex_;
    std::optional<kvn::scheduler> scheduler_;

    kvn::safe_callback<void()> _callback_on_connected;
    kvn::safe_callback<void()> _callback_on_disconnected;
    kvn::safe_callback_map<uint16_t, void(ByteArray payload)> _callbacks_on_value_changed;
};

}  // namespace SimpleBLE
