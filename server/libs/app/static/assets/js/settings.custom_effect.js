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

    $('input[type=range]').on('input', e => {
        $(`span[for='${$(e.currentTarget).attr('id')}']`).text(e.currentTarget.value);
    });

    $('#custom_effect_colors').on('click', '.remove_color_btn', (event) => {
        if ($('#custom_effect_colors .custom_effect_color_row').length <= 1) {
            new Toast('Keep at least one color.').error();
            return;
        }
        $(event.currentTarget).closest('.custom_effect_color_row').remove();
    });

    $('#add_color_btn').on('click', () => {
        if ($('#custom_effect_colors .custom_effect_color_row').length >= 6) {
            new Toast('A custom effect can use up to 6 colors.').error();
            return;
        }
        $('#custom_effect_colors').append(colorRowHtml('#00a0ff'));
    });

    $('#save_btn').on('click', () => {
        saveCustomEffect();
    });

    $('#demo_custom_effect_btn').on('click', () => {
        demoCustomEffect();
    });

    $('#delete_custom_effect_btn').on('click', () => {
        deleteCustomEffect();
    });
});

const colorRowHtml = (hexColor) => `
    <div class="custom_effect_color_row">
        <input type="color" class="custom_effect_color_input" value="${hexColor}">
        <button type="button" class="btn btn-secondary btn-sm remove_color_btn">Remove</button>
    </div>
`;

const hexToRgb = (hexColor) => {
    const value = hexColor.replace('#', '');
    return [
        parseInt(value.slice(0, 2), 16),
        parseInt(value.slice(2, 4), 16),
        parseInt(value.slice(4, 6), 16)
    ];
};

const collectSettings = () => {
    const colors = [];
    $('#custom_effect_colors .custom_effect_color_input').each((_, input) => {
        colors.push(hexToRgb(input.value));
    });
    const settings = {
        name: $('#custom_effect_name').val().trim(),
        colors
    };

    $('#settingsForm .setting_input').each((_, input) => {
        const field = $(input);
        const key = field.attr('id');
        if (field.is(':checkbox')) {
            settings[key] = field.prop('checked');
        } else if (field.attr('type') === 'range') {
            settings[key] = Number(field.val());
        }
    });

    if (settings.width !== undefined) {
        settings.width = Math.round(settings.width);
    }
    return settings;
};

const saveCustomEffect = () => {
    const effectId = $('#custom_effect_id').val();
    const settings = collectSettings();
    if (!settings.name) {
        new Toast('Enter a name for the effect.').error();
        return;
    }

    $.ajax({
        url: '/api/effects/custom',
        type: 'PUT',
        data: JSON.stringify({ effect: effectId, settings }),
        contentType: 'application/json;charset=UTF-8'
    }).done((response) => {
        $('#custom_effect_heading').text(response.name);
        $('#custom_effect_breadcrumb').text(response.name);
        document.title = `MLSC | ${response.name}`;
        new Toast('Effect settings saved.').success();
    }).fail((data) => {
        console.log(data.responseText);
        new Toast('Error while saving effect settings.').error();
    });
};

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
