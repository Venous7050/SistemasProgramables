import { Component, input } from '@angular/core';
import { QRCodeComponent } from 'angularx-qrcode';
import { Material } from '../../interfaces/material.interfaces';

@Component({
  selector: 'material-qr',
  imports: [QRCodeComponent],
  templateUrl: './material-qr.html',
})
export class MaterialQr {
  public material = input.required<Material>();
}
