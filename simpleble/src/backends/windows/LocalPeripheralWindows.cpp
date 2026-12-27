#include "LocalPeripheralWindows.h"

#include <algorithm>
#include <chrono>
#include <exception>
#include <optional>
#include <utility>

#include <simpleble/Exceptions.h>

#include "CommonUtils.h"
#include "LocalServiceWindows.h"
#include "LoggingInternal.h"
#include "MtaManager.h"
#include "Utils.h"
#include "winrt/Windows.Foundation.Collections.h"
#include "winrt/Windows.Foundation.Metadata.h"

namespace SimpleBLE::Local {

using namespace winrt::Windows::Devices::Bluetooth::Advertisement;
using namespace winrt::Windows::Devices::Bluetooth::GenericAttributeProfile;

PeripheralWindows::PeripheralWindows(winrt::Windows::Devices::Bluetooth::BluetoothAdapter adapter)
    : _adapter(std::move(adapter)) {}

void PeripheralWindows::ClientSession::close() noexcept {
    if (!session) {
        return;
    }
    try {
        if (status_changed_token) {
            session.SessionStatusChanged(status_changed_token);
        }
    } catch (const std::exception& ex) {
        SIMPLEBLE_LOG_WARN(fmt::format("Failed to remove Windows client session handler: {}", ex.what()));
    } catch (...) {
        SIMPLEBLE_LOG_WARN("Failed to remove Windows client session handler");
    }
    status_changed_token = {};

    try {
        session.Close();
    } catch (const std::exception& ex) {
        SIMPLEBLE_LOG_WARN(fmt::format("Failed to close Windows client session: {}", ex.what()));
    } catch (...) {
        SIMPLEBLE_LOG_WARN("Failed to close Windows client session");
    }
    session = nullptr;
}

PeripheralWindows::~PeripheralWindows() {
    _callback_on_client_connected.unload();
    _callback_on_client_disconnected.unload();
    try {
        stop();
    } catch (const std::exception& ex) {
        SIMPLEBLE_LOG_WARN(fmt::format("Failed to stop Windows local peripheral during cleanup: {}", ex.what()));
    } catch (...) {
        SIMPLEBLE_LOG_WARN("Failed to stop Windows local peripheral during cleanup");
    }

    std::scoped_lock lock(_lifecycle_mutex);
    _services.clear();
    _run.reset();
}

void* PeripheralWindows::underlying() const {
    return reinterpret_cast<void*>(const_cast<winrt::Windows::Devices::Bluetooth::BluetoothAdapter*>(&_adapter));
}

void PeripheralWindows::add_advertised_service(BluetoothUUID service_uuid) {
    std::scoped_lock lock(_lifecycle_mutex);
    _ensure_mutable();
    _advertised_service_uuids.push_back(std::move(service_uuid));
}

void PeripheralWindows::add_advertised_service(std::vector<BluetoothUUID> service_uuids) {
    std::scoped_lock lock(_lifecycle_mutex);
    _ensure_mutable();
    for (auto& service_uuid : service_uuids) {
        _advertised_service_uuids.push_back(std::move(service_uuid));
    }
}

void PeripheralWindows::set_advertised_manufacturer_data(uint16_t company_id, ByteArray data) {
    std::scoped_lock lock(_lifecycle_mutex);
    _ensure_mutable();
    _advertised_manufacturer_data[company_id] = std::move(data);
}

void PeripheralWindows::set_advertised_service_data(BluetoothUUID service_uuid, ByteArray data) {
    std::scoped_lock lock(_lifecycle_mutex);
    _ensure_mutable();
    _advertised_service_data[std::move(service_uuid)] = std::move(data);
}

void PeripheralWindows::set_connectable(bool connectable) {
    std::scoped_lock lock(_lifecycle_mutex);
    _ensure_mutable();
    _connectable = connectable;
}

std::shared_ptr<ServiceBase> PeripheralWindows::add_service(BluetoothUUID uuid) {
    std::scoped_lock lock(_lifecycle_mutex);
    _ensure_mutable();
    auto service = std::make_shared<ServiceWindows>(std::move(uuid));
    _services.push_back(service);
    return service;
}

std::vector<std::shared_ptr<ServiceBase>> PeripheralWindows::services() {
    std::scoped_lock lock(_lifecycle_mutex);
    return {_services.begin(), _services.end()};
}

void PeripheralWindows::remove_all_services() {
    std::scoped_lock lock(_lifecycle_mutex);
    _ensure_mutable();
    _services.clear();
}

void PeripheralWindows::start() {
    std::scoped_lock lock(_lifecycle_mutex);
    if (_started.load()) {
        return;
    }
    if (_services.empty() && _advertised_manufacturer_data.empty() && _advertised_service_data.empty()) {
        throw Exception::OperationFailed(
            "Windows peripheral mode requires at least one local service or manufacturer data.");
    }
    if (_services.empty()) {
        // Publishers aren't connectable and Windows reserves all service data sections for GATT providers.
        if (_connectable || !_advertised_service_data.empty()) {
            throw Exception::OperationNotSupported();
        }
        // A publisher can't advertise service UUIDs, as Windows reserves them for GATT service providers.
        if (!_advertised_service_uuids.empty()) {
            throw Exception::OperationFailed(
                fmt::format("Advertised service UUID {} is not hosted by this local peripheral.",
                            _advertised_service_uuids.front()));
        }
        try {
            _start_publisher();
        } catch (...) {
            _stop_advertising();
            throw;
        }
        _started.store(true);
        return;
    }
    // GATT service providers can't advertise manufacturer data, and don't start advertising when they aren't
    // connectable.
    if (!_advertised_manufacturer_data.empty() || !_connectable) {
        throw Exception::OperationNotSupported();
    }
    if (!winrt::Windows::Foundation::Metadata::ApiInformation::IsPropertyPresent(
            L"Windows.Devices.Bluetooth.BluetoothAdapter", L"IsPeripheralRoleSupported") ||
        !_adapter.IsPeripheralRoleSupported()) {
        throw Exception::OperationNotSupported();
    }

    const auto hosted_service = [this](const BluetoothUUID& requested_uuid) {
        const auto requested_guid = uuid_to_guid(requested_uuid);
        const auto service = std::find_if(_services.begin(), _services.end(), [&](const auto& candidate) {
            return uuid_to_guid(candidate->uuid()) == requested_guid;
        });
        if (service == _services.end()) {
            throw Exception::OperationFailed(
                fmt::format("Advertised service UUID {} is not hosted by this local peripheral.", requested_uuid));
        }
        return *service;
    };

    std::map<std::shared_ptr<ServiceWindows>, const ByteArray*> service_data;
    for (const auto& [uuid, data] : _advertised_service_data) {
        service_data.emplace(hosted_service(uuid), &data);
    }
    if (!service_data.empty() && !winrt::Windows::Foundation::Metadata::ApiInformation::IsPropertyPresent(
            L"Windows.Devices.Bluetooth.GenericAttributeProfile.GattServiceProviderAdvertisingParameters",
            L"ServiceData")) {
        throw Exception::OperationNotSupported();
    }

    std::vector<std::shared_ptr<ServiceWindows>> publication_order;
    publication_order.reserve(_services.size());
    for (const auto& requested_uuid : _advertised_service_uuids) {
        const auto service = hosted_service(requested_uuid);
        if (std::find(publication_order.begin(), publication_order.end(), service) == publication_order.end()) {
            publication_order.push_back(service);
        }
    }
    for (const auto& service : _services) {
        if (std::find(publication_order.begin(), publication_order.end(), service) == publication_order.end()) {
            publication_order.push_back(service);
        }
    }

    auto run = std::make_shared<RunState>();
    auto weak_self = weak_from_this();
    std::weak_ptr<RunState> weak_run = run;
    const ServiceWindows::SessionObserver session_observer = [weak_self, weak_run](const GattSession& session) {
        const auto state = weak_run.lock();
        if (!state || !state->active->load()) {
            return;
        }
        if (auto self = weak_self.lock()) {
            try {
                self->_observe_session(state, session);
            } catch (const std::exception& ex) {
                SIMPLEBLE_LOG_WARN(fmt::format("Failed to observe a Windows local peripheral client: {}", ex.what()));
            } catch (...) {
                SIMPLEBLE_LOG_WARN("Failed to observe a Windows local peripheral client");
            }
        }
    };
    _run = run;

    try {
        for (const auto& service : _services) {
            const auto it = service_data.find(service);
            service->set_service_data(it == service_data.end() ? std::nullopt : std::optional<ByteArray>(*it->second));
            service->freeze();
            service->create_native(session_observer, run->active);
        }

        WinRT::MtaManager::get().execute_sync([&publication_order]() {
            for (const auto& service : publication_order) {
                // WinRT publishes each primary GATT service through its own provider. Starting every provider keeps
                // the complete GATT table available. Windows owns the shared advertisement payload and may omit UUIDs
                // that do not fit, reporting StartedWithoutAllAdvertisementData for those providers.
                service->start_advertising();
            }
        });
        // Wait on the calling thread so the process-wide MTA executor remains available to scanning, GATT I/O,
        // notifications, and status events while Windows finishes publishing the providers.
        for (const auto& service : publication_order) {
            service->wait_until_advertising();
        }
        _started.store(true);
    } catch (...) {
        const auto start_error = std::current_exception();
        run->active->store(false);
        _clear_client_sessions(run);
        if (_stop_advertising()) {
            SIMPLEBLE_LOG_WARN(
                "Windows reported an error while rolling back advertising; the native providers were released.");
        }
        for (const auto& service : _services) {
            service->destroy_native();
            service->unfreeze();
        }
        _run.reset();
        _started.store(false);
        SIMPLEBLE_LOG_ERROR("Failed to start Windows local peripheral");
        std::rethrow_exception(start_error);
    }
}

void PeripheralWindows::stop() {
    std::scoped_lock lock(_lifecycle_mutex);
    if (!_started.load()) {
        return;
    }

    const auto run = _run;
    if (run) {
        run->active->store(false);
        _clear_client_sessions(run);
    }

    const auto stop_error = _stop_advertising();
    for (const auto& service : _services) {
        service->destroy_native();
        service->unfreeze();
    }
    _run.reset();
    _started.store(false);
    if (stop_error) {
        std::rethrow_exception(stop_error);
    }
}

bool PeripheralWindows::is_started() { return _started.load(); }

bool PeripheralWindows::is_advertising() {
    std::scoped_lock lock(_lifecycle_mutex);
    if (!_started.load()) {
        return false;
    }
    return WinRT::MtaManager::get().execute_sync<bool>([this]() {
        if (_publisher) {
            return _publisher->publisher.Status() == BluetoothLEAdvertisementPublisherStatus::Started;
        }
        return std::all_of(_services.begin(), _services.end(),
                           [](const auto& service) { return service->is_advertising(); });
    });
}

void PeripheralWindows::set_callback_on_client_connected(std::function<void(BluetoothAddress)> on_client_connected) {
    if (on_client_connected) {
        _callback_on_client_connected.load(std::move(on_client_connected));
    } else {
        _callback_on_client_connected.unload();
    }
}

void PeripheralWindows::set_callback_on_client_disconnected(
    std::function<void(BluetoothAddress)> on_client_disconnected) {
    if (on_client_disconnected) {
        _callback_on_client_disconnected.load(std::move(on_client_disconnected));
    } else {
        _callback_on_client_disconnected.unload();
    }
}

void PeripheralWindows::_ensure_mutable() const {
    if (_started.load()) {
        throw Exception::OperationFailed("The local peripheral cannot be changed while it is started.");
    }
}

void PeripheralWindows::_start_publisher() {
    auto state = std::make_shared<Publisher>();
    std::weak_ptr<Publisher> weak_state = state;
    _publisher = state;

    WinRT::MtaManager::get().execute_sync([this, &state, weak_state]() {
        BluetoothLEAdvertisement advertisement;
        for (const auto& [company_id, data] : _advertised_manufacturer_data) {
            advertisement.ManufacturerData().Append(
                BluetoothLEManufacturerData(company_id, bytearray_to_ibuffer(data)));
        }

        state->publisher = BluetoothLEAdvertisementPublisher(advertisement);
        state->status_changed_token = state->publisher.StatusChanged(
            [weak_state](const BluetoothLEAdvertisementPublisher&,
                         const BluetoothLEAdvertisementPublisherStatusChangedEventArgs& args) {
                if (auto current = weak_state.lock()) {
                    {
                        std::scoped_lock lock(current->mutex);
                        current->status = args.Status();
                        current->error = args.Error();
                    }
                    current->cv.notify_all();
                }
            });
        state->publisher.Start();
    });

    std::unique_lock lock(state->mutex);
    state->cv.wait_for(lock, std::chrono::seconds(5), [&state]() {
        return state->status == BluetoothLEAdvertisementPublisherStatus::Started ||
               state->status == BluetoothLEAdvertisementPublisherStatus::Aborted;
    });
    if (state->status != BluetoothLEAdvertisementPublisherStatus::Started) {
        throw Exception::OperationFailed(fmt::format("Windows failed to start advertising (status {}, WinRT error {}).",
                                                     static_cast<int32_t>(state->status),
                                                     static_cast<int32_t>(state->error)));
    }
}

void PeripheralWindows::_observe_session(const std::shared_ptr<RunState>& run, const GattSession& session) {
    if (!run || !run->active->load() || !session) {
        return;
    }

    const auto [key, address] = _session_identity(session);
    ClientSession previous;
    {
        std::scoped_lock lock(run->clients_mutex);
        if (!run->active->load()) {
            return;
        }
        const auto existing = run->client_sessions.find(key);
        // NOTE: Windows creates a new GattSession object for every request coming from the same client.
        // Replacing (and closing) the tracked session breaks notifications, so we keep the original one
        // until it gets closed.
        if (existing != run->client_sessions.end() && !_is_session_closed(existing->second.session)) {
            return;
        }
        if (existing == run->client_sessions.end()) {
            run->client_sessions.emplace(key, ClientSession{session, {}, address, false});
        } else {
            previous = std::move(existing->second);
            existing->second = ClientSession{session, {}, address, previous.connected};
        }
    }
    previous.close();

    auto weak_self = weak_from_this();
    std::weak_ptr<RunState> weak_run = run;
    winrt::event_token token{};
    try {
        token = session.SessionStatusChanged([weak_self, weak_run, key](const GattSession& sender,
                                                                        const GattSessionStatusChangedEventArgs& args) {
            const auto state = weak_run.lock();
            if (!state || !state->active->load()) {
                return;
            }
            if (auto self = weak_self.lock()) {
                try {
                    self->_on_session_status_changed(state, key, sender, args);
                } catch (const std::exception& ex) {
                    SIMPLEBLE_LOG_WARN(fmt::format("Failed to handle a Windows client session change: {}", ex.what()));
                } catch (...) {
                    SIMPLEBLE_LOG_WARN("Failed to handle a Windows client session change");
                }
            }
        });
    } catch (...) {
        {
            std::scoped_lock lock(run->clients_mutex);
            const auto it = run->client_sessions.find(key);
            if (it != run->client_sessions.end() && winrt::get_abi(it->second.session) == winrt::get_abi(session)) {
                run->client_sessions.erase(it);
            }
        }
        ClientSession failed{session, {}, address, false};
        failed.close();
        throw;
    }

    GattSessionStatus status;
    try {
        status = session.SessionStatus();
    } catch (...) {
        {
            std::scoped_lock lock(run->clients_mutex);
            const auto it = run->client_sessions.find(key);
            if (it != run->client_sessions.end() && winrt::get_abi(it->second.session) == winrt::get_abi(session)) {
                run->client_sessions.erase(it);
            }
        }
        ClientSession failed{session, token, address, false};
        failed.close();
        throw;
    }

    ClientSession closed;
    bool notify_connected = false;
    bool notify_disconnected = false;
    {
        std::scoped_lock lock(run->clients_mutex);
        const auto it = run->client_sessions.find(key);
        if (it == run->client_sessions.end() || winrt::get_abi(it->second.session) != winrt::get_abi(session)) {
            closed = ClientSession{session, token, address, false};
        } else if (!run->active->load()) {
            it->second.status_changed_token = token;
            closed = std::move(it->second);
            run->client_sessions.erase(it);
        } else {
            it->second.status_changed_token = token;
            if (status == GattSessionStatus::Active && !it->second.connected) {
                it->second.connected = true;
                notify_connected = true;
            } else if (status == GattSessionStatus::Closed) {
                notify_disconnected = it->second.connected;
                closed = std::move(it->second);
                run->client_sessions.erase(it);
            }
        }
    }

    closed.close();
    if (notify_connected && run->active->load()) {
        SAFE_CALLBACK_CALL(_callback_on_client_connected, address);
    } else if (notify_disconnected && run->active->load()) {
        SAFE_CALLBACK_CALL(_callback_on_client_disconnected, address);
    }
}

void PeripheralWindows::_on_session_status_changed(const std::shared_ptr<RunState>& run, const std::string& key,
                                                   const GattSession& sender,
                                                   const GattSessionStatusChangedEventArgs& args) {
    BluetoothAddress address;
    ClientSession closed;
    bool notify_connected = false;
    bool notify_disconnected = false;
    {
        std::scoped_lock lock(run->clients_mutex);
        const auto it = run->client_sessions.find(key);
        if (!run->active->load() || it == run->client_sessions.end() ||
            winrt::get_abi(it->second.session) != winrt::get_abi(sender)) {
            return;
        }

        address = it->second.address;
        if (args.Status() == GattSessionStatus::Active && !it->second.connected) {
            it->second.connected = true;
            notify_connected = true;
        } else if (args.Status() == GattSessionStatus::Closed) {
            notify_disconnected = it->second.connected;
            closed = std::move(it->second);
            run->client_sessions.erase(it);
        }
    }

    closed.close();
    if (notify_connected && run->active->load()) {
        SAFE_CALLBACK_CALL(_callback_on_client_connected, address);
    } else if (notify_disconnected && run->active->load()) {
        SAFE_CALLBACK_CALL(_callback_on_client_disconnected, address);
    }
}

std::exception_ptr PeripheralWindows::_stop_advertising() noexcept {
    std::exception_ptr first_error;
    try {
        WinRT::MtaManager::get().execute_sync([this, &first_error]() {
            if (_publisher && _publisher->publisher) {
                try {
                    _publisher->publisher.StatusChanged(_publisher->status_changed_token);
                    _publisher->publisher.Stop();
                } catch (...) {
                    first_error = std::current_exception();
                }
            }
            for (const auto& service : _services) {
                try {
                    service->stop_advertising();
                } catch (...) {
                    if (!first_error) {
                        first_error = std::current_exception();
                    }
                }
            }
        });
    } catch (...) {
        if (!first_error) {
            first_error = std::current_exception();
        }
    }
    _publisher.reset();
    return first_error;
}

void PeripheralWindows::_clear_client_sessions(const std::shared_ptr<RunState>& run) noexcept {
    if (!run) {
        return;
    }
    run->active->store(false);

    std::map<std::string, ClientSession> sessions;
    {
        std::scoped_lock lock(run->clients_mutex);
        sessions.swap(run->client_sessions);
    }
    for (auto& entry : sessions) {
        entry.second.close();
    }
}

std::pair<std::string, BluetoothAddress> PeripheralWindows::_session_identity(const GattSession& session) {
    const std::string device_id = winrt::to_string(session.DeviceId().Id());
    const BluetoothAddress address = _bluetooth_address_from_id(device_id);
    if (!address.empty()) {
        return {device_id, address};
    }
    return {device_id, device_id};
}

bool PeripheralWindows::_is_session_closed(const GattSession& session) noexcept {
    try {
        return !session || session.SessionStatus() == GattSessionStatus::Closed;
    } catch (...) {
        return true;
    }
}

}  // namespace SimpleBLE::Local
