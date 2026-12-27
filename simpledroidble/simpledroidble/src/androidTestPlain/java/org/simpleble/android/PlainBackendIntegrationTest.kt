package org.simpleble.android

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.async
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.buffer
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.take
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeout
import kotlinx.coroutines.yield
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.time.Duration.Companion.milliseconds
import kotlin.time.TimeSource

@RunWith(AndroidJUnit4::class)
class PlainBackendIntegrationTest {
    private var adapter: Adapter? = null
    private var peripheral: Peripheral? = null

    @After
    fun cleanUp() {
        runBlocking {
            runCatching { adapter?.takeIf { it.scanIsActive }?.scanStop() }
            runCatching { peripheral?.takeIf { it.isConnected }?.disconnect() }
        }
    }

    @Test
    fun scanConnectReadNotifyAndDisconnect() = runBlocking {
        assertEquals(BuildConfig.VERSION_NAME, SimpleDroidBle.getVersion())
        val activeAdapter = Adapter.getAdapters().single()
        adapter = activeAdapter
        assertEquals("Plain Adapter", activeAdapter.identifier)

        val found = async { withTimeout(2_000) { activeAdapter.onScanFound.first() } }
        yield()
        activeAdapter.scanStart()
        val activePeripheral = found.await()
        peripheral = activePeripheral
        activeAdapter.scanStop()

        assertEquals("Plain Peripheral", activePeripheral.identifier)
        activePeripheral.connect()
        assertTrue(activePeripheral.isConnected)

        val services = activePeripheral.services()
        val service = services.first { it.uuid == BluetoothUUID("0000180f-0000-1000-8000-00805f9b34fb") }
        val characteristic = service.characteristics.single()
        assertTrue(characteristic.canRead)
        assertTrue(characteristic.canNotify)
        assertArrayEquals(
            byteArrayOf(100),
            activePeripheral.read(service.uuid, characteristic.uuid)
        )
        val descriptor = characteristic.descriptors.single()
        assertArrayEquals(
            byteArrayOf(0x00, 0x00),
            activePeripheral.read(
                service.uuid,
                characteristic.uuid,
                descriptor.uuid
            )
        )
        activePeripheral.write(
            service.uuid,
            characteristic.uuid,
            descriptor.uuid,
            byteArrayOf(0x01, 0x00)
        )

        val writeService = services.first { it.uuid == BluetoothUUID("0000fff0-0000-1000-8000-00805f9b34fb") }
        val writeCharacteristic = writeService.characteristics.single {
            it.uuid == BluetoothUUID("0000fff1-0000-1000-8000-00805f9b34fb")
        }
        assertTrue(writeCharacteristic.canWriteRequest)
        assertTrue(writeCharacteristic.canWriteCommand)
        activePeripheral.writeRequest(
            writeService.uuid,
            writeCharacteristic.uuid,
            byteArrayOf(0x01, 0x02)
        )
        activePeripheral.writeCommand(
            writeService.uuid,
            writeCharacteristic.uuid,
            byteArrayOf(0x00, 0x7f, 0x80.toByte(), 0xff.toByte())
        )
        assertArrayEquals(
            byteArrayOf(0x00, 0x7f, 0x80.toByte(), 0xff.toByte()),
            activePeripheral.read(writeService.uuid, writeCharacteristic.uuid)
        )
        assertArrayEquals(
            byteArrayOf(0x00, 0x7f, 0x80.toByte(), 0xff.toByte()),
            withTimeout(3_000) {
                activePeripheral.indicate(writeService.uuid, writeCharacteristic.uuid).first()
            }
        )

        val firstPayload = withTimeout(3_000) {
            activePeripheral.notify(
                service.uuid,
                characteristic.uuid
            ).first()
        }
        assertArrayEquals(byteArrayOf(100), firstPayload)

        // A collector that falls behind gets every value sent meanwhile, at once, instead of losing them.
        // NOTE: buffer(0) adds no room of its own, so the values wait in the flow's buffer.
        val arrivals = mutableListOf<TimeSource.Monotonic.ValueTimeMark>()
        withTimeout(10_000) {
            activePeripheral.notify(service.uuid, characteristic.uuid).buffer(0).take(4).collect {
                arrivals += TimeSource.Monotonic.markNow()
                // PLAIN notifies once a second, so this falls about three values behind.
                if (arrivals.size == 1) delay(3_500)
            }
        }
        val catchUp = arrivals[3] - arrivals[1]
        assertTrue("The values sent during the delay took $catchUp to arrive", catchUp < 500.milliseconds)

        val secondPayload = withTimeout(3_000) {
            activePeripheral.notify(
                service.uuid,
                characteristic.uuid
            ).first()
        }
        assertArrayEquals(byteArrayOf(100), secondPayload)

        activePeripheral.disconnect()
        assertTrue(!activePeripheral.isConnected)
    }

    @Test
    fun localAdvertisedServiceData() = runBlocking {
        val activeAdapter = Adapter.getAdapters().single()
        adapter = activeAdapter
        val local = activeAdapter.createLocalPeripheral(InstrumentationRegistry.getInstrumentation().targetContext)
        val serviceUuid = BluetoothUUID("0000fff0-0000-1000-8000-00805f9b34fb")
        local.setAdvertisedServiceData(serviceUuid, byteArrayOf())
        local.setAdvertisedServiceData(serviceUuid, byteArrayOf(0x00, 0xff.toByte()))
        try {
            local.start()
            assertThrows(SimpleDroidBleException::class.java) {
                local.setAdvertisedServiceData(serviceUuid, byteArrayOf())
            }
            activeAdapter.scanFor(250)
            val beacon = activeAdapter.scanGetResults().single { it.identifier == "Plain Adapter Peripheral" }
            assertEquals(serviceUuid, beacon.services().single().uuid)
        } finally {
            local.stop()
        }
    }

    @Test
    fun localManufacturerDataWithoutConnections() = runBlocking {
        val activeAdapter = Adapter.getAdapters().single()
        adapter = activeAdapter
        val local = activeAdapter.createLocalPeripheral(InstrumentationRegistry.getInstrumentation().targetContext)
        local.setAdvertisedManufacturerData(0x004c, byteArrayOf(0x02))
        local.setAdvertisedManufacturerData(0x004c, byteArrayOf(0x02, 0x15))
        local.setConnectable(false)
        try {
            local.start()
            activeAdapter.scanFor(250)
            val beacon = activeAdapter.scanGetResults().single { it.identifier == "Plain Adapter Peripheral" }
            assertArrayEquals(byteArrayOf(0x02, 0x15), beacon.manufacturerData()[0x004c])
            assertFalse(beacon.isConnectable)
        } finally {
            local.stop()
        }
    }

    @Test
    fun localGattLoopback() = runBlocking {
        val activeAdapter = Adapter.getAdapters().single()
        adapter = activeAdapter
        val local = activeAdapter.createLocalPeripheral(InstrumentationRegistry.getInstrumentation().targetContext)
        val serviceUuid = BluetoothUUID("0000fff0-0000-1000-8000-00805f9b34fb")
        val valueUuid = BluetoothUUID("0000fff1-0000-1000-8000-00805f9b34fb")
        val value = local.addService(serviceUuid).addCharacteristic(
            valueUuid,
            LocalCharacteristicCapability.Read,
            LocalCharacteristicCapability.WriteRequest,
            LocalCharacteristicCapability.Notify
        )
        val payload = byteArrayOf(0x00, 0xff.toByte(), 0x80.toByte())
        value.value = payload
        local.addAdvertisedService(serviceUuid)
        try {
            local.start()
            assertTrue(local.isStarted)
            assertTrue(local.isAdvertising)
            activeAdapter.scanFor(250)
            val peer = activeAdapter.scanGetResults().single { it.identifier == "Plain Adapter Peripheral" }
            peripheral = peer
            peer.connect()
            assertArrayEquals(payload, peer.read(serviceUuid, valueUuid))
            value.setReadHandler { byteArrayOf(0x42) }
            assertArrayEquals(byteArrayOf(0x42), peer.read(serviceUuid, valueUuid))
            value.setReadHandler(null)
            peer.writeRequest(serviceUuid, valueUuid, byteArrayOf(0x12))
            assertArrayEquals(byteArrayOf(0x12), value.value)

            val subscribed = async { withTimeout(2_000) { value.onSubscribed.first() } }
            val notification = async { withTimeout(3_000) { peer.notify(serviceUuid, valueUuid).first() } }
            subscribed.await()
            value.value = payload
            assertArrayEquals(payload, notification.await())
            local.stop()
            assertTrue(!peer.isConnected)
            assertTrue(!local.isStarted)
        } finally {
            local.stop()
        }
    }

    @Test
    fun indicateOnSubscribedRunsBeforeHandshakeWrite() = runBlocking {
        withEchoPeripheral { peer, service, writeChar, _, indicateChar ->
            val response = withTimeout(3_000) {
                peer.indicate(service, indicateChar, onSubscribed = {
                    peer.writeRequest(service, writeChar, byteArrayOf(0x01, 0x02))
                }).first()
            }
            assertArrayEquals(byteArrayOf(0x01, 0x02), response)
        }
    }

    @Test
    fun notifyOnSubscribedSignalsExternalWaiter() = runBlocking {
        withEchoPeripheral { peer, service, writeChar, notifyChar, _ ->
            val subscribed = CompletableDeferred<Unit>()
            val received = CompletableDeferred<ByteArray>()
            val collector = launch {
                peer.notify(service, notifyChar, onSubscribed = {
                    subscribed.complete(Unit)
                }).collect { data ->
                    received.complete(data)
                }
            }
            withTimeout(3_000) { subscribed.await() }
            peer.writeRequest(service, writeChar, byteArrayOf(0x03, 0x04))
            assertArrayEquals(byteArrayOf(0x03, 0x04), withTimeout(3_000) { received.await() })
            collector.cancelAndJoin()
        }
    }

    @Test
    fun onSubscribedIsSkippedWhenSubscriptionFails() = runBlocking {
        withEchoPeripheral { peer, service, _, notifyChar, _ ->
            var called = false
            try {
                peer.indicate(service, notifyChar, onSubscribed = { called = true }).first()
                fail("Expected indicate() on a notify-only characteristic to fail")
            } catch (_: SimpleDroidBleException) {
                // Expected.
            }
            assertFalse(called)
        }
    }

    @Test
    fun exceptionInOnSubscribedStillUnsubscribes() = runBlocking {
        withEchoPeripheral { peer, service, writeChar, notifyChar, _ ->
            try {
                peer.notify(service, notifyChar, onSubscribed = {
                    throw IllegalStateException("handshake failed")
                }).collect {}
                fail("Expected exception from onSubscribed")
            } catch (error: IllegalStateException) {
                assertEquals("handshake failed", error.message)
            }

            val afterError = withTimeout(3_000) {
                peer.notify(service, notifyChar, onSubscribed = {
                    peer.writeRequest(service, writeChar, byteArrayOf(0x05, 0x06))
                }).first()
            }
            assertArrayEquals(byteArrayOf(0x05, 0x06), afterError)
        }
    }

    private suspend fun withEchoPeripheral(
        block: suspend (
            peer: Peripheral,
            service: BluetoothUUID,
            writeChar: BluetoothUUID,
            notifyChar: BluetoothUUID,
            indicateChar: BluetoothUUID
        ) -> Unit
    ) {
        val activeAdapter = Adapter.getAdapters().single()
        adapter = activeAdapter
        val local = activeAdapter.createLocalPeripheral(InstrumentationRegistry.getInstrumentation().targetContext)
        val serviceUuid = BluetoothUUID("0000fff0-0000-1000-8000-00805f9b34fb")
        val writeUuid = BluetoothUUID("0000fff1-0000-1000-8000-00805f9b34fb")
        val notifyUuid = BluetoothUUID("0000fff2-0000-1000-8000-00805f9b34fb")
        val indicateUuid = BluetoothUUID("0000fff3-0000-1000-8000-00805f9b34fb")
        val service = local.addService(serviceUuid)
        val writeChar = service.addCharacteristic(writeUuid, LocalCharacteristicCapability.WriteRequest)
        val notifyChar = service.addCharacteristic(notifyUuid, LocalCharacteristicCapability.Notify)
        val indicateChar = service.addCharacteristic(indicateUuid, LocalCharacteristicCapability.Indicate)
        writeChar.setWriteHandler { request ->
            notifyChar.value = request
            indicateChar.value = request
        }
        local.addAdvertisedService(serviceUuid)
        try {
            local.start()
            activeAdapter.scanFor(250)
            val peer = activeAdapter.scanGetResults().single { it.identifier == "Plain Adapter Peripheral" }
            peripheral = peer
            peer.connect()
            block(peer, serviceUuid, writeUuid, notifyUuid, indicateUuid)
        } finally {
            local.stop()
        }
    }
}
