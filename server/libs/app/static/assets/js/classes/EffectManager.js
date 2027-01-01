import Toast from './Toast.js';


// classes/EffectManager.js
export default class EffectManager {
    /**
     * Call API to get all effect IDs and set click listener for all effect buttons.
     * @param {Device|undefined} currentDevice
     */
    constructor(currentDevice) {

        if (!['', 'dashboard'].includes(window.location.pathname.split("/").pop())) {
            return;
        }

        /**
         * @type {import('./Device').Device|undefined}
         */
        this.currentDevice = currentDevice;

        this.allEffects = [];

        $.ajax('/api/resources/effects').done((data) => {
            this._injectCustomEffects(data.custom || {});
            this.allEffects = [
                ...Object.keys(data.special),
                ...Object.keys(data.music),
                ...Object.keys(data.non_music)
            ];
            // Listen for effect change on click.
            this.allEffects.forEach(effect => {
                $(`#${effect}`).on('click', () => {
                    this.switchEffect(effect);
                });
            });
        })
    }

    /**
     * Add saved custom effects to the dashboard lists.
     * @param {Object.<string, {name: string, category: string}>} customEffects
     */
    _injectCustomEffects(customEffects) {
        const lists = {
            special: $('#dashboard-list-special').first(),
            non_music: $('#dashboard-list-none-music'),
            music: $('#dashboard-list-music')
        };
        const icons = {
            special: 'fa-solid fa-wand-magic-sparkles',
            non_music: 'fa-solid fa-palette',
            music: 'fa-solid fa-music'
        };
        const editButton = '<i class="feather icon-edit edit_button" aria-hidden="true"></i>';
        const activeIndicator = '<i class="active_indicator d-none" aria-hidden="true"></i>';

        Object.entries(customEffects).forEach(([effectId, effect]) => {
            if ($(`#${effectId}`).length) {
                return;
            }

            const category = effect.category || 'non_music';
            const list = lists[category] || lists.non_music;
            const card = $(`
                <div class="col-sm-6 col-md-4 col-lg-3 col-xl-2 mb-4">
                    <div id="${effectId}" class="card m-auto h-100 dashboard_effect">
                        <div class="card-block text-center">
                            <i class="${icons[category] || icons.non_music}" aria-hidden="true"></i>
                            <p class="mt-4 mb-0">${effect.name}</p>
                        </div>
                    </div>
                </div>
            `);
            card.append(editButton).append(activeIndicator);
            list.append(card);
        });

        $('.edit_button').off('click.customEffect').on('click.customEffect', e => {
            window.location.href = `/effects/${$(e.currentTarget).siblings().get(0).id}`;
        });
    }

    /**
     * Call API to set effect.
     * @param {string} effect
     */
    switchEffect(effect) {
        if (!this.allEffects.includes(effect) || !this.currentDevice) return;

        const data = this._apiDataBuilder(effect);

        $.ajax({
            url: "/api/effect/active",
            type: "POST",
            data: JSON.stringify(data),
            contentType: 'application/json;charset=UTF-8'
        }).done((data) => {
            // UI and State Updates should be here.
            this.currentDevice.setCycleStatusStyle();

            if (data.devices) {
                this.currentDevice.setActiveEffectStyle(data.devices.map(x => x.effect));
            } else if (data.effect) {
                this.currentDevice.setActiveEffectStyle([data.effect]);
            }

        }).fail((data) => {
            console.log(JSON.parse(data.responseText));
            new Toast("Error while setting effect.").error();
        });
    }

    /**
     * Build a POST request data object for setting an effect.
     * @param {string} effect
     * @returns {{effect: string} | {devices: {device: string, effect: string}[]} | {device: string, effect: string}}
    */
    _apiDataBuilder(effect) {
        if (this.currentDevice.id === 'all_devices') {  // For all devices.
            return { effect };
        }

        if (this.currentDevice.isGroup) {  // For all devices in a group.
            const assignedDevices = jinja_groups.find(g => g.id === this.currentDevice.id).assigned_to;
            const devices = Object.keys(assignedDevices).map(device => ({
                device,
                effect
            }));
            return { devices };
        }

        // For single device.
        return { device: this.currentDevice.id, effect };
    }
}
