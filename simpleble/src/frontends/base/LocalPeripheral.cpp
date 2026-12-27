#include <simpleble/local/Peripheral.h>

#include <algorithm>
#include <cctype>
#include <utility>

#include "BuildVec.h"
#include "LocalPeripheralBase.h"

using namespace SimpleBLE;
using namespace SimpleBLE::Local;

bool Peripheral::initialized() const { return internal_ != nullptr; }

PeripheralBase* Peripheral::operator->() {
    if (!initialized()) throw Exception::NotInitialized();

    return internal_.get();
}

const PeripheralBase* Peripheral::operator->() const {
    if (!initialized()) throw Exception::NotInitialized();

    return internal_.get();
}

void* Peripheral::underlying() const { return (*this)->underlying(); }

void Peripheral::add_advertised_service(BluetoothUUID service_uuid) {
    (*this)->add_advertised_service(std::move(service_uuid));
}

void Peripheral::add_advertised_service(std::vector<BluetoothUUID> service_uuids) {
    (*this)->add_advertised_service(std::move(service_uuids));
}

void Peripheral::set_advertised_manufacturer_data(uint16_t company_id, ByteArray data) {
    (*this)->set_advertised_manufacturer_data(company_id, std::move(data));
}

void Peripheral::set_advertised_service_data(BluetoothUUID service_uuid, ByteArray data) {
    std::transform(service_uuid.begin(), service_uuid.end(), service_uuid.begin(),
                   [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    (*this)->set_advertised_service_data(std::move(service_uuid), std::move(data));
}

void Peripheral::set_connectable(bool connectable) { (*this)->set_connectable(connectable); }

Service Peripheral::add_service(BluetoothUUID uuid) { return Factory::build((*this)->add_service(std::move(uuid))); }

std::vector<Service> Peripheral::services() { return Factory::vector((*this)->services()); }

void Peripheral::remove_all_services() { (*this)->remove_all_services(); }

void Peripheral::start() { (*this)->start(); }

void Peripheral::stop() { (*this)->stop(); }

bool Peripheral::is_started() { return (*this)->is_started(); }

bool Peripheral::is_advertising() { return (*this)->is_advertising(); }

void Peripheral::set_callback_on_client_connected(
    std::function<void(BluetoothAddress client_address)> on_client_connected) {
    (*this)->set_callback_on_client_connected(std::move(on_client_connected));
}

void Peripheral::set_callback_on_client_disconnected(
    std::function<void(BluetoothAddress client_address)> on_client_disconnected) {
    (*this)->set_callback_on_client_disconnected(std::move(on_client_disconnected));
}
