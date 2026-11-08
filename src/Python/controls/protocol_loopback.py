"""Demonstrations only. All addresses are fixed to IPv4 loopback."""
import asyncio
from bacpypes3.app import Application
from bacpypes3.local.device import DeviceObject
from bacpypes3.local.networkport import NetworkPortObject
from bacpypes3.local.analog import AnalogInputObject
from bacpypes3.ipv4.link import IPv4DatagramServer
from bacpypes3.pdu import IPv4Address, LocalStation


def _loopback_destination(address):
    host, sep, port = address.partition(':')
    if host != '127.0.0.1' or not sep or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise ValueError('only 127.0.0.1 unicast is allowed')
    return address


_original_indication = IPv4DatagramServer.indication


async def _guarded_indication(server, pdu):
    destination = pdu.pduDestination
    if not isinstance(destination, (IPv4Address, LocalStation)):
        raise ValueError('broadcast or non-IPv4 destination rejected')
    host, port = (destination.addrTuple if isinstance(destination, IPv4Address)
                  else IPv4Address(destination).addrTuple)
    _loopback_destination(f'{host}:{port}')
    return await _original_indication(server, pdu)


def _app(port, instance, sensor=False):
    device = DeviceObject(objectIdentifier=('device', instance), objectName=f'device-{instance}', vendorIdentifier=999)
    network = NetworkPortObject(f'127.0.0.1/32:{port}', objectIdentifier=('network-port', 1), objectName='loopback')
    objects = [device, network]
    if sensor:
        objects.append(AnalogInputObject(objectIdentifier=('analog-input', 1), objectName='temperature', presentValue=21.5, units='degrees-celsius'))
    return Application.from_object_list(objects)


def _bound_port(app):
    """Port the OS gave an application created with port 0 (bacpypes3 0.0.110 internals)."""
    link = next(iter(app.link_layers.values()))
    return link.server.local_transport.get_extra_info('sockname')[1]


async def bacnet_demo():
    server = client = None
    IPv4DatagramServer.indication = _guarded_indication
    try:
        # Port 0: the OS picks free ports, so parallel runs cannot collide.
        server = _app(0, 1001, True)
        client = _app(0, 1002)
        await asyncio.sleep(0.2)
        return float(await asyncio.wait_for(client.read_property(f'127.0.0.1:{_bound_port(server)}', 'analog-input,1', 'present-value'), 2))
    finally:
        if client is not None:
            client.close()
        if server is not None:
            server.close()
        IPv4DatagramServer.indication = _original_indication
        await asyncio.sleep(0)


# XKNX's published frame and cEMI codecs are used, not invented packet layouts.
import socket
from xknx.knxip import (KNXIPFrame, HPAI, ConnectRequest, ConnectResponse,
                        ConnectResponseData, TunnellingRequest, TunnellingAck,
                        ErrorCode)
from xknx.cemi import CEMIFrame, CEMILData, CEMIMessageCode
from xknx.telegram import Telegram, GroupAddress, IndividualAddress
from xknx.telegram.apci import GroupValueRead, GroupValueResponse
from xknx.dpt import DPTArray
from adapters import encode_dpt9, decode_dpt9, map_fc03_temperature


def _socket():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(('127.0.0.1', 0))
    s.setblocking(False)
    return s


def _packet(body):
    return KNXIPFrame.init_from_body(body).to_knx()


def _cemi(payload, code):
    telegram = Telegram(destination_address=GroupAddress('1/2/3'),
                        source_address=IndividualAddress('1.1.1'), payload=payload)
    return CEMIFrame(code=code, data=CEMILData.init_from_telegram(telegram)).to_knx()


async def _knx_server(sock):
    loop = asyncio.get_running_loop()
    peer = None
    expected = 0
    while True:
        raw, address = await loop.sock_recvfrom(sock, 2048)
        if address[0] != '127.0.0.1':
            continue
        try:
            frame, rest = KNXIPFrame.from_knx(raw)
            if rest:
                continue
            body = frame.body
            if isinstance(body, ConnectRequest):
                # Ignore advertised endpoints; reply only to source on loopback.
                peer, expected = address, 0
                response = ConnectResponse(1, data_endpoint=HPAI(*sock.getsockname()),
                    crd=ConnectResponseData(individual_address=IndividualAddress('1.1.1')))
                await loop.sock_sendto(sock, _packet(response), peer)
            elif isinstance(body, TunnellingRequest) and address == peer:
                valid = body.communication_channel_id == 1 and body.sequence_counter == expected
                code = ErrorCode.E_NO_ERROR if valid else ErrorCode.E_SEQUENCE_NUMBER
                ack = TunnellingAck(1, body.sequence_counter, code)
                await loop.sock_sendto(sock, _packet(ack), peer)
                if not valid:
                    continue
                expected = (expected + 1) % 256
                cemi = CEMIFrame.from_knx(body.raw_cemi)
                telegram = cemi.data.telegram()
                if (cemi.code == CEMIMessageCode.L_DATA_REQ and
                    telegram.destination_address == GroupAddress('1/2/3') and
                    isinstance(telegram.payload, GroupValueRead)):
                    response = GroupValueResponse(DPTArray(encode_dpt9(21.5)))
                    indication = TunnellingRequest(1, 0, _cemi(response, CEMIMessageCode.L_DATA_IND))
                    await loop.sock_sendto(sock, _packet(indication), peer)
        except (ValueError, IndexError, TypeError):
            continue


async def knx_timeout_demo():
    loop = asyncio.get_running_loop()
    client, silent = _socket(), _socket()
    try:
        hpai = HPAI(*client.getsockname())
        await loop.sock_sendto(client, _packet(ConnectRequest(hpai, hpai)), silent.getsockname())
        await asyncio.wait_for(loop.sock_recvfrom(client, 2048), .05)
    finally:
        client.close()
        silent.close()


async def knx_demo():
    loop = asyncio.get_running_loop()
    server, client = _socket(), _socket()
    task = asyncio.create_task(_knx_server(server))
    remote = server.getsockname()
    async def receive():
        raw, source = await asyncio.wait_for(loop.sock_recvfrom(client, 2048), 1)
        if source != remote:
            raise ValueError('unexpected source')
        frame, rest = KNXIPFrame.from_knx(raw)
        if rest:
            raise ValueError('trailing data')
        return frame.body
    try:
        hpai = HPAI(*client.getsockname())
        await loop.sock_sendto(client, _packet(ConnectRequest(hpai, hpai)), remote)
        connected = await receive()
        if not isinstance(connected, ConnectResponse) or connected.status_code != ErrorCode.E_NO_ERROR:
            raise ValueError('connect failed')
        request = TunnellingRequest(connected.communication_channel, 0,
            _cemi(GroupValueRead(), CEMIMessageCode.L_DATA_REQ))
        await loop.sock_sendto(client, _packet(request), remote)
        ack = await receive()
        if not isinstance(ack, TunnellingAck) or ack.status_code != ErrorCode.E_NO_ERROR or ack.sequence_counter != 0:
            raise ValueError('tunnel ack failed')
        indication = await receive()
        if not isinstance(indication, TunnellingRequest) or indication.communication_channel_id != connected.communication_channel:
            raise ValueError('unexpected indication')
        telegram = CEMIFrame.from_knx(indication.raw_cemi).data.telegram()
        if telegram.destination_address != GroupAddress('1/2/3') or not isinstance(telegram.payload, GroupValueResponse):
            raise ValueError('unexpected group value')
        await loop.sock_sendto(client, _packet(TunnellingAck(connected.communication_channel, indication.sequence_counter)), remote)
        return decode_dpt9(bytes(telegram.payload.value.value))
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        client.close()
        server.close()


if __name__ == '__main__':
    print('BACnet analog-input,1 present-value:', asyncio.run(bacnet_demo()), 'degC')
    print('KNX 1/2/3 DPT 9.001:', asyncio.run(knx_demo()), 'degC')
