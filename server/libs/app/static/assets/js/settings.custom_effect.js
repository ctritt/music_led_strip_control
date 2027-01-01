import { Device } from './classes/Device.js';
import Toast from './classes/Toast.js';

let currentDeviceId = 'all_devices';

$(() => {
    $('.navbar-content').trigger('mouseover');
    $('#effect_list').slideDown();

    if (jinja_devices.length) {
        const devicesById = jinja_devices.reduce((obj, device) => {
            obj[device.id] = device.name;
            return obj;
        }, {});
        const baseGroup = new Device({ assigned_to: devicesById, id: 'all_devices', name: 'All Devices' });
        const devices = jinja_devices.map(d => new Device(d));
        const groups = [baseGroup, ...jinja_groups.map(g => new Device(g))];
        const current = [...devices, ...groups].find(item => item.isCurrent);
        currentDeviceId = current ? current.id : 'all_devices';

        [...devices, ...groups].forEach(item => {
            $(item.link).on('click', () => {
                currentDeviceId = item.id;
            });
        });
    }

    $('#demo_custom_effect_btn').on('click', () => {
        demoCustomEffect();
    });

    $('#delete_custom_effect_btn').on('click', () => {
        deleteCustomEffect();
    });
});

const buildActiveEffectPayload = (deviceId, effect) => {
    if (deviceId === 'all_devices') {
        return { effect };
    }

    if (deviceId.startsWith('group_')) {
        const assignedDevices = jinja_groups.find(group => group.id === deviceId).assigned_to;
        return {
            devices: Object.keys(assignedDevices).map(device => ({ device, effect }))
        };
    }

    return { device: deviceId, effect };
};

const demoCustomEffect = () => {
    const effectId = $('#custom_effect_id').val();
    $.ajax({
        url: '/api/effect/active',
        type: 'POST',
        data: JSON.stringify(buildActiveEffectPayload(currentDeviceId, effectId)),
        contentType: 'application/json;charset=UTF-8'
    }).done(() => {
        new Toast('Custom effect demo started.').success();
    }).fail((data) => {
        console.log(data.responseText);
        new Toast('Could not demo this effect.').error();
    });
};

const deleteCustomEffect = () => {
    const effectId = $('#custom_effect_id').val();
    $.ajax({
        url: '/api/effects/custom',
        type: 'DELETE',
        data: JSON.stringify({ effect: effectId }),
        contentType: 'application/json;charset=UTF-8'
    }).done(() => {
        new Toast('Custom effect deleted.').success();
        window.location.href = '/effects/effect_create';
    }).fail((data) => {
        console.log(data.responseText);
        new Toast('Could not delete this effect.').error();
    });
};
